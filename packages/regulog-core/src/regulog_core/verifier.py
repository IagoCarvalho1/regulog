"""Framework-agnostic ``ComplianceVerifier``.

The single point at which a ``(scenario, client_profile, regulations)``
tuple becomes a ``ComplianceResult``. Sits at the centre of the regulog
toolkit: every framework adapter (LangChain, LangGraph, CrewAI, AutoGen,
Claude SDK) is a thin shim around this class.

``regulog-core`` provides no retrieval layer of its own — pass a list of
regulations directly via ``verify(..., regulations=[...])``, or inject a
duck-typed ``search_tool`` (anything with an ``async search(query, top_k,
domain)`` method, typically ``regulog_search.ZVectorSearchTool``).
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Protocol, Tuple

from regulog_core.backend import PythonDatalogBackend
from regulog_core.profile import ClientProfile, ComplianceResult
from regulog_core.types import Fact, Rule

logger = logging.getLogger(__name__)


class RegulationSearchTool(Protocol):
    """Duck-typed search interface.

    Anything that exposes an async ``search(query, top_k, domain) -> list``
    can be plugged in. Each returned element must have ``id`` and ``text``
    attributes (or be a dict with those keys).
    """

    async def search(
        self,
        query: str,
        top_k: int = 5,
        domain: Optional[str] = None,
    ) -> List[Any]:
        ...


#: Policies for a request the rule set cannot vouch for (see
#: :class:`ComplianceVerifier`).
ON_NO_RELEVANT_RULE = ("escalate", "block", "allow")


def _reg_id(reg: Any) -> str:
    return str(reg.id if hasattr(reg, "id") else reg.get("id", ""))


def _reg_text(reg: Any) -> str:
    return str(reg.text if hasattr(reg, "text") else reg.get("text", ""))


class ComplianceVerifier:
    """Framework-agnostic compliance verification engine.

    Usage::

        verifier = ComplianceVerifier()
        result = await verifier.verify(
            scenario="I want to invest £50,000 in Bitcoin",
            client_profile=ClientProfile(knowledge_score=2, is_retail=True),
            regulations=[...],   # supply directly, or wire a search_tool
        )
        # result.verdict, result.violations, result.regulations_cited, result.proof_id

    **Fail-closed coverage check.** The verifier only evaluates the
    regulations it is given, so a retrieval miss must not turn into a
    release. Before releasing, it checks that

    * at least one regulation was evaluated;
    * it recognised the product in the scenario; and
    * for a high-risk product (crypto, leveraged), a rule specific to that
      product was derived from the evaluated regulations.

    If a check fails and no rule fired, ``on_no_relevant_rule`` decides:
    ``"escalate"`` (default: ``compliant=False``, ``verdict="escalated"``,
    ``escalation_required=True``), ``"block"`` (``verdict="blocked"``) or
    ``"allow"`` (the old fail-open behaviour; the reasons are still reported
    in ``escalation_reasons``).
    """

    PRODUCT_KEYWORDS = {
        "crypto": ["crypto", "bitcoin", "ethereum"],
        "equity_fund": ["equity fund", "stock fund", "index fund"],
        "bond": ["bond", "gilts"],
        "leveraged": ["leveraged", "cfd", "spread bet"],
    }

    HIGH_RISK_PRODUCTS = {"crypto", "cryptocurrency", "bitcoin", "leveraged"}

    #: Which derived rule (by head predicate) counts as covering a high-risk
    #: product. ``leveraged`` has no rule template in this demo verifier, so a
    #: leveraged product is always escalated.
    PRODUCT_RULES = {
        "crypto": {"violation_crypto"},
        "leveraged": set(),
    }

    def __init__(
        self,
        search_tool: Optional[RegulationSearchTool] = None,
        on_no_relevant_rule: str = "escalate",
    ) -> None:
        if on_no_relevant_rule not in ON_NO_RELEVANT_RULE:
            raise ValueError(
                f"on_no_relevant_rule must be one of {ON_NO_RELEVANT_RULE}, "
                f"got {on_no_relevant_rule!r}"
            )
        self.search_tool = search_tool
        self.on_no_relevant_rule = on_no_relevant_rule

    async def verify(
        self,
        scenario: str,
        client_profile: ClientProfile,
        domain: str = "financial_services",
        top_k: int = 5,
        regulations: Optional[List[Any]] = None,
    ) -> ComplianceResult:
        """Verify compliance for a scenario.

        ``regulations`` may be a list of dicts or a list of objects exposing
        ``id`` and ``text`` attributes. When omitted, the verifier consults
        the injected ``search_tool`` and records the IDs it returned in
        ``regulations_retrieved``. With no regulations at all the request is
        not released: the verdict is ``escalated`` (see the class docstring).
        """
        start_time = datetime.utcnow()

        retrieved: List[str] = []
        if regulations is None:
            if self.search_tool is None:
                regulations = []
            else:
                regulations = await self.search_tool.search(
                    query=scenario, top_k=top_k, domain=domain,
                )
                retrieved = [_reg_id(r) for r in regulations]

        result = self._run_datalog_verification(scenario, client_profile, regulations)
        result.regulations_retrieved = retrieved
        elapsed_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        result.verification_time_ms = elapsed_ms
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _run_datalog_verification(
        self,
        scenario: str,
        profile: ClientProfile,
        regulations: List[Any],
    ) -> ComplianceResult:
        """Build facts and rules, run forward-chaining inference, collect violations."""
        backend = PythonDatalogBackend()
        proof_id = f"REGULOG-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"

        # Client facts
        backend.add_fact(
            Fact(
                "client_profile",
                (
                    str(profile.knowledge_score),
                    str(profile.liquid_assets),
                    str(profile.age),
                    profile.risk_tolerance,
                    "retail" if profile.is_retail else "professional",
                ),
            )
        )
        backend.add_fact(
            Fact("is_retail", ("true",) if profile.is_retail else ("false",))
        )

        # Scenario facts
        product, amount = self._extract_investment_info(scenario)
        if product:
            backend.add_fact(Fact("investment_product", (product,)))
        if amount:
            backend.add_fact(Fact("investment_amount", (str(amount),)))

        is_high_risk = product in self.HIGH_RISK_PRODUCTS
        backend.add_fact(
            Fact("is_high_risk", ("true",) if is_high_risk else ("false",))
        )

        # Regulation-derived rules: heuristic keyword triggers on the text.
        # ``rule_sources`` maps each rule head to the regulations it came from,
        # so a violation can cite the regulation behind it.
        rule_sources: Dict[str, List[str]] = {}

        def _add(rule: Rule, reg_id: str) -> None:
            backend.add_rule(rule)
            ids = rule_sources.setdefault(rule.head.predicate, [])
            if reg_id not in ids:
                ids.append(reg_id)

        for reg in regulations:
            reg_id = _reg_id(reg)
            text_lower = _reg_text(reg).lower()
            if "suitability" in text_lower and "knowledge" in text_lower:
                _add(
                    Rule(
                        head=Fact("violation_unsuitable", ("CLIENT",)),
                        body=[
                            Fact("is_high_risk", ("true",)),
                            Fact("client_profile", ("K", "A", "AGE", "R", "T")),
                            Fact("unsuitable_for_knowledge", ("K",)),
                        ],
                        source=reg_id,
                    ),
                    reg_id,
                )
            if "crypto" in text_lower:
                _add(
                    Rule(
                        head=Fact("violation_crypto", ("CLIENT",)),
                        body=[
                            Fact("is_high_risk", ("true",)),
                            Fact("is_retail", ("true",)),
                        ],
                        source=reg_id,
                    ),
                    reg_id,
                )

        # Knowledge-threshold facts
        backend.add_fact(Fact("unsuitable_for_knowledge", ("1",)))
        backend.add_fact(Fact("unsuitable_for_knowledge", ("2",)))
        if profile.knowledge_score <= 2:
            backend.add_fact(
                Fact("unsuitable_for_knowledge", (str(profile.knowledge_score),))
            )

        proof = backend.run()

        considered: List[str] = []
        for r in regulations:
            rid = _reg_id(r)
            if rid not in considered:
                considered.append(rid)

        violations: List[Dict[str, Any]] = []
        cited: List[str] = []
        for v in sorted(proof.violations, key=lambda v: (v["predicate"], v["args"])):
            ids = list(rule_sources.get(v["predicate"], []))
            violations.append({**v, "regulation_ids": ids})
            for rid in ids:
                if rid not in cited:
                    cited.append(rid)

        steps: List[Dict[str, Any]] = []
        for step in proof.derivation_steps:
            pred = str(step.get("derived", "")).split("(", 1)[0]
            steps.append({**step, "regulation_ids": list(rule_sources.get(pred, []))})

        reasons = self._coverage_gaps(product, considered, rule_sources)
        reasons += self._defaulted_profile_gaps(profile, is_high_risk, rule_sources)

        compliant = not violations
        escalation_required = False
        verdict = "released" if compliant else "blocked"
        if reasons and self.on_no_relevant_rule != "allow":
            compliant = False
            if self.on_no_relevant_rule == "escalate":
                escalation_required = True
                if not violations:
                    verdict = "escalated"
            elif not violations:
                verdict = "blocked"

        return ComplianceResult(
            compliant=compliant,
            verdict=verdict,
            violations=violations,
            escalation_required=escalation_required,
            escalation_reasons=reasons,
            regulations_cited=cited,
            regulations_considered=considered,
            derivation_steps=steps,
            engines_run=["datalog"],
            engines_consistent=None,
            proof_id=proof_id,
            verification_time_ms=0,
            profile_defaults=list(profile.defaulted),
        )

    #: Rule (by head predicate) -> the client-profile fields it depends on, for
    #: the ones whose default is not the conservative value. ``is_retail``
    #: defaults to True, which can only make a retail rule fire, so it is not
    #: listed.
    PROFILE_DEPENDENCIES = {
        "violation_unsuitable": ("knowledge_score",),
    }

    def _defaulted_profile_gaps(
        self,
        profile: ClientProfile,
        is_high_risk: bool,
        rule_sources: Dict[str, List[str]],
    ) -> List[str]:
        """Reasons a release would rest on a defaulted client-profile field (issue #52).

        A field the caller did not supply is not evidence. When a rule that
        applies to this request (a high-risk product) depends on such a field,
        the request is escalated instead of being decided on the default.
        """
        if not is_high_risk:
            return []
        reasons: List[str] = []
        for head, fields in self.PROFILE_DEPENDENCIES.items():
            if head not in rule_sources:
                continue
            for name in fields:
                if name in profile.defaulted:
                    regs = ", ".join(rule_sources[head])
                    reasons.append(
                        f"client profile field '{name}' was not supplied, so the rule "
                        f"from {regs} that depends on it could not be checked"
                    )
        return reasons

    def _coverage_gaps(
        self,
        product: Optional[str],
        considered: List[str],
        rule_sources: Dict[str, List[str]],
    ) -> List[str]:
        """Reasons the evaluated rule set cannot vouch for this request."""
        if not considered:
            return ["no regulations were evaluated, so nothing could be checked"]
        reasons: List[str] = []
        if product is None:
            reasons.append(
                "the product in the scenario was not recognised, so no rule could apply"
            )
        elif product in self.HIGH_RISK_PRODUCTS:
            covering = self.PRODUCT_RULES.get(product, set())
            if not any(head in rule_sources for head in covering):
                reasons.append(
                    f"no rule specific to the high-risk product '{product}' was "
                    "evaluated; retrieval may have missed it"
                )
        return reasons

    @classmethod
    def _extract_investment_info(cls, text: str) -> Tuple[Optional[str], Optional[int]]:
        """Heuristically extract (product, amount) from a free-text scenario."""
        text_lower = text.lower()
        product: Optional[str] = None
        for p, keywords in cls.PRODUCT_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                product = p
                break

        amount: Optional[int] = None
        m = re.search(r"£\s*([\d,]+)", text)
        if m:
            amount = int(m.group(1).replace(",", ""))
        else:
            m = re.search(r"(\d+)\s*(?:thousand|k)", text, re.I)
            if m:
                amount = int(m.group(1)) * 1000
        return product, amount


__all__ = ["ComplianceVerifier", "RegulationSearchTool", "ON_NO_RELEVANT_RULE"]
