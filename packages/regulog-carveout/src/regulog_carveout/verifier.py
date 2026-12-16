"""``CarveoutVerifier``: a drop-in for ``ComplianceVerifier`` backed by a carveout pack.

It has the same ``verify(scenario, client_profile, ...)`` interface and
returns a :class:`~regulog_carveout.mapping.CarveoutComplianceResult`, so
every regulog adapter (``ComplianceGate``, the LangGraph graph, the LangChain
tool, CrewAI, AutoGen, the Claude Agent SDK guard), the CLI and the server
can use it by passing ``verifier=``.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from regulog_core import ClientProfile
from regulog_core.provenance import new_proof_id

from regulog_carveout._compat import require_carveout
from regulog_carveout.extractors import default_extractors, run_extractors
from regulog_carveout.facts import FactBook, assemble, parse_scenario
from regulog_carveout.mapping import CarveoutComplianceResult, error_result, map_decision

_PACKS: Dict[str, Any] = {}
_LOCK = threading.Lock()

#: Pass as ``extractors=`` to use the deterministic extractors for the pack.
DEFAULT = "default"


def load_pack(pack: Union[str, Path, Any]) -> Any:
    """Load (and cache) a carveout pack by id or directory; a ``Pack`` passes through."""
    carveout = require_carveout()
    if isinstance(pack, carveout.Pack):
        return pack
    key = str(pack)
    with _LOCK:
        if key not in _PACKS:
            _PACKS[key] = carveout.load_pack(pack)
        return _PACKS[key]


def _profile(client_profile: Any) -> Optional[ClientProfile]:
    if client_profile is None or isinstance(client_profile, ClientProfile):
        return client_profile
    if isinstance(client_profile, Mapping):
        keys = ("knowledge_score", "liquid_assets", "age", "risk_tolerance", "is_retail")
        return ClientProfile(**{k: client_profile[k] for k in keys if k in client_profile})
    raise TypeError(f"client_profile must be a ClientProfile or a dict, got "
                    f"{type(client_profile).__name__}")


class CarveoutVerifier:
    """Check an agent's action against a carveout rule pack.

    ``pack``
        A carveout pack id (``"uk-financial-promotion"``), a pack directory or
        a loaded ``carveout.Pack``.
    ``facts``
        Structured facts the deployment knows (route a: the most reliable).
        They are recorded as supplied by ``facts_source``. Nested mappings are
        flattened (``{"comm": {"form": ...}}`` is ``comm.form``).
    ``extractors``
        ``"default"`` (the deterministic extractors for the pack, possibly
        none), a list of extractors, or ``[]`` for supplied facts only. Add a
        :class:`regulog_carveout.llm.LLMFactExtractor` to opt into LLM
        extraction (route c).
    ``require_approved``
        carveout's own switch, on by default: only approved rules can clear
        *or* convict an action, so with today's draft packs every applicable
        rule escalates. ``False`` shows what the draft rules say; label any
        output produced that way.
    ``certify``
        Also have the Lean 4 kernel check each decision (needs Lean); the
        certificate hash is recorded. A check that cannot be certified is not
        released.

    Per call, facts can also come from ``verify(..., facts=...)`` (source
    ``call``) or from the scenario itself (:func:`regulog_carveout.scenario_with_facts`,
    source ``call:scenario``). A fact two sources disagree about is left
    unknown. Anything carveout cannot decide is ``escalated``, never released.
    """

    def __init__(
        self,
        pack: Union[str, Path, Any],
        *,
        facts: Optional[Mapping[str, Any]] = None,
        facts_source: str = "deployment",
        extractors: Union[str, Sequence[Any]] = DEFAULT,
        require_approved: bool = True,
        certify: bool = False,
    ) -> None:
        self._pack_ref = pack
        self._pack: Any = None
        self.facts = dict(facts or {})
        self.facts_source = facts_source
        self._extractors_arg = extractors
        self.require_approved = require_approved
        self.certify = certify

    # -- pack and extractors -------------------------------------------------

    @property
    def pack(self) -> Any:
        if self._pack is None:
            self._pack = load_pack(self._pack_ref)
        return self._pack

    def _loaded_by_id(self) -> bool:
        ref = self._pack_ref
        return isinstance(ref, str) and "/" not in ref and "\\" not in ref \
            and not Path(ref).is_dir()

    @property
    def pack_id(self) -> str:
        return str(self.pack.pack)

    @property
    def extractors(self) -> List[Any]:
        if isinstance(self._extractors_arg, str):
            if self._extractors_arg != DEFAULT:
                raise ValueError(f"extractors must be {DEFAULT!r} or a list")
            return default_extractors(self.pack_id)
        return list(self._extractors_arg)

    # -- the drop-in interface ----------------------------------------------

    async def verify(
        self,
        scenario: str,
        client_profile: Any = None,
        domain: str = "financial_services",
        top_k: int = 5,
        regulations: Optional[List[Any]] = None,
        *,
        facts: Optional[Mapping[str, Any]] = None,
    ) -> CarveoutComplianceResult:
        """Same signature as ``ComplianceVerifier.verify`` (plus ``facts``).

        ``regulations`` is ignored (carveout decides with its own pack) and
        recorded in the audit trail; ``domain`` and ``top_k`` are accepted for
        compatibility.
        """
        return self.check(scenario, client_profile, facts=facts, regulations=regulations)

    def check(
        self,
        scenario: str,
        client_profile: Any = None,
        *,
        facts: Optional[Mapping[str, Any]] = None,
        regulations: Optional[List[Any]] = None,
        extracted_override: Optional[Sequence[Any]] = None,
    ) -> CarveoutComplianceResult:
        """Synchronous :meth:`verify`. Never raises for bad input: it escalates."""
        proof_id = new_proof_id()
        carveout = require_carveout()
        pack_id = str(getattr(self._pack_ref, "pack", self._pack_ref))
        book: Optional[FactBook] = None
        try:
            pack = self.pack
            pack_id = pack.pack
            text, envelope = parse_scenario(scenario if isinstance(scenario, str) else "")
            profile = _profile(client_profile)
            supplied: List[Tuple[str, Optional[Mapping[str, Any]]]] = [
                (self.facts_source, self.facts),
                ("call", dict(facts) if facts else None),
                ("call:scenario", envelope),
            ]
            book, decision, inputs = self.decide(pack, text, profile, supplied,
                                                 extracted_override)
        except Exception as exc:  # fail closed: bad facts, a broken pack, anything
            return error_result(f"{type(exc).__name__}: {exc}", proof_id=proof_id,
                                pack_id=pack_id, book=book,
                                carveout_version=carveout.__version__)

        extra: List[str] = []
        if regulations:
            extra.append(f"{len(regulations)} regulation(s) passed by the caller were not "
                         "used: carveout decides with its own pack")
        result = map_decision(pack, decision, book, proof_id=proof_id,
                              carveout_version=carveout.__version__, extra_audit=extra)
        result.profile_defaults = list(profile.defaulted) if profile is not None else []
        result.carveout["inputs"] = inputs
        if self.certify:
            self._certify(pack, decision, result)
        return result

    # -- internals ----------------------------------------------------------

    def decide(
        self,
        pack: Any,
        text: str,
        profile: Optional[ClientProfile],
        supplied: Sequence[Tuple[str, Optional[Mapping[str, Any]]]],
        extracted_override: Optional[Sequence[Any]] = None,
    ) -> Tuple[FactBook, Any, Dict[str, Any]]:
        """Extract, assemble and check. Returns ``(facts, carveout decision, inputs)``;
        ``inputs`` is what a proof record needs to replay the check."""
        carveout = require_carveout()
        specs = pack.all_fact_specs()
        if extracted_override is not None:
            extracted = list(extracted_override)
            report = [{"name": "stored", "deterministic": True, "ran": True,
                       "note": "facts extracted when the proof was recorded"}]
        else:
            extracted, report = run_extractors(self.extractors, pack.pack, text, profile, specs)
        book = assemble(specs, supplied, extracted, report)
        decision = carveout.check(pack, book.facts, require_approved=self.require_approved)
        inputs = {
            "pack": pack.pack,
            # A pack loaded from a directory rather than by id: replay loads it from here.
            "pack_dir": None if self._loaded_by_id() else pack.path,
            "text": text,
            "client_profile": profile.supplied() if profile is not None else None,
            "supplied": [[src, dict(f)] for src, f in supplied if f],
            "extracted": [{"name": e.name, "value": e.value, "evidence": e.evidence,
                           "extractor": e.extractor} for e in extracted],
            "extractors": [r["name"] for r in report],
            "deterministic": all(r.get("deterministic") for r in report),
            "require_approved": self.require_approved,
            "facts": dict(book.facts),
        }
        return book, decision, inputs

    def _certify(self, pack: Any, decision: Any, result: CarveoutComplianceResult) -> None:
        carveout = require_carveout()
        try:
            cert = carveout.certify(pack, decision.inputs,
                                    require_approved=decision.require_approved)
        except Exception as exc:  # Lean missing, build failure ...
            info: Dict[str, Any] = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
        else:
            info = {"passed": bool(cert.passed), "cert_sha256": cert.cert_sha256,
                    "decision_id": cert.decision.decision_id,
                    "matches_decision": cert.decision.decision_id == decision.decision_id}
        result.carveout["certificate"] = info
        result.audit_trail.append(
            "Lean certificate: " + (f"passed, sha256 {info['cert_sha256']}" if info["passed"]
                                    else f"NOT passed ({info.get('error', 'kernel rejected')})"))
        if result.verdict == "released" and not (info["passed"] and info.get("matches_decision")):
            result.verdict = "escalated"
            result.compliant = False
            result.escalation_required = True
            result.escalation_reasons.append(
                "certification was requested but the decision was not certified")


__all__ = ["CarveoutVerifier", "DEFAULT", "load_pack"]
