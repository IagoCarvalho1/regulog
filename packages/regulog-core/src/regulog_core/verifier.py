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
from typing import Any, List, Optional, Protocol, Tuple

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


class ComplianceVerifier:
    """Framework-agnostic compliance verification engine.

    Usage::

        verifier = ComplianceVerifier()
        result = await verifier.verify(
            scenario="I want to invest £50,000 in Bitcoin",
            client_profile=ClientProfile(knowledge_score=2, is_retail=True),
            regulations=[...],   # supply directly, or wire a search_tool
        )
        # result.compliant, result.violations, result.regulations_cited, result.proof_id
    """

    PRODUCT_KEYWORDS = {
        "crypto": ["crypto", "bitcoin", "ethereum"],
        "equity_fund": ["equity fund", "stock fund"],
        "bond": ["bond", "gilts"],
        "leveraged": ["leveraged", "cfd", "spread bet"],
    }

    HIGH_RISK_PRODUCTS = {"crypto", "cryptocurrency", "bitcoin", "leveraged"}

    def __init__(self, search_tool: Optional[RegulationSearchTool] = None) -> None:
        self.search_tool = search_tool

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
        the injected ``search_tool``; with no search tool configured and no
        regulations provided, the verifier returns a vacuously-compliant
        result against an empty rule set (callers should supply regulations
        explicitly to get a meaningful verdict).
        """
        start_time = datetime.utcnow()

        if regulations is None:
            if self.search_tool is None:
                regulations = []
            else:
                regulations = await self.search_tool.search(
                    query=scenario, top_k=top_k, domain=domain,
                )

        result = self._run_datalog_verification(scenario, client_profile, regulations)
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

        # Regulation-derived rules — heuristic text triggers, kept identical to the
        # legacy verifier so existing tests continue to pass byte-for-byte.
        for reg in regulations:
            if hasattr(reg, "text"):
                reg_text = reg.text
            else:
                reg_text = reg.get("text", "")
            text_lower = reg_text.lower()
            if "suitability" in text_lower and "knowledge" in text_lower:
                backend.add_rule(
                    Rule(
                        head=Fact("violation_unsuitable", ("CLIENT",)),
                        body=[
                            Fact("is_high_risk", ("true",)),
                            Fact("client_profile", ("K", "A", "AGE", "R", "T")),
                            Fact("unsuitable_for_knowledge", ("K",)),
                        ],
                    )
                )
            if "crypto" in text_lower:
                backend.add_rule(
                    Rule(
                        head=Fact("violation_crypto", ("CLIENT",)),
                        body=[
                            Fact("is_high_risk", ("true",)),
                            Fact("is_retail", ("true",)),
                        ],
                    )
                )

        # Knowledge-threshold facts
        backend.add_fact(Fact("unsuitable_for_knowledge", ("1",)))
        backend.add_fact(Fact("unsuitable_for_knowledge", ("2",)))
        if profile.knowledge_score <= 2:
            backend.add_fact(
                Fact("unsuitable_for_knowledge", (str(profile.knowledge_score),))
            )

        proof = backend.run()

        regulations_cited: List[str] = []
        for r in regulations:
            if hasattr(r, "id"):
                regulations_cited.append(r.id)
            else:
                regulations_cited.append(r.get("id", ""))

        return ComplianceResult(
            compliant=len(proof.violations) == 0,
            violations=proof.violations,
            regulations_cited=regulations_cited,
            proof_id=proof_id,
            engines_consistent=True,
            verification_time_ms=0,
        )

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


__all__ = ["ComplianceVerifier", "RegulationSearchTool"]
