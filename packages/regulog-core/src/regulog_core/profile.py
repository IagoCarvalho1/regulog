"""Client profile + compliance result types.

Both are framework-agnostic dataclasses — every adapter, framework
integration, and storage backend in the regulog toolkit consumes / produces
them as the canonical wire shapes.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple


#: The value used for each :class:`ClientProfile` field the caller did not supply.
PROFILE_DEFAULTS: Dict[str, Any] = {
    "knowledge_score": 3,
    "liquid_assets": 0,
    "age": 35,
    "risk_tolerance": "medium",
    "is_retail": True,
}


@dataclass
class ClientProfile:
    """The risk profile of a client receiving a recommendation or promotion.

    A field that is not supplied (or is ``None``) takes the value in
    :data:`PROFILE_DEFAULTS` and is listed in ``defaulted``, so a verifier can
    tell a supplied value from a default. A default never counts as evidence:
    when a rule that could fire depends on a defaulted field, the verifier
    escalates instead of releasing (issue #52). ``is_retail=True`` is the
    conservative default; ``knowledge_score=3`` is not, which is why it is
    tracked.
    """

    knowledge_score: int = None  # type: ignore[assignment]  # 1-5, 1 = no investment knowledge
    liquid_assets: int = None  # type: ignore[assignment]  # in the client's currency
    age: int = None  # type: ignore[assignment]
    risk_tolerance: str = None  # type: ignore[assignment]  # "low" | "medium" | "high"
    is_retail: bool = None  # type: ignore[assignment]
    defaulted: Tuple[str, ...] = field(default=(), init=False, compare=False)

    def __post_init__(self) -> None:
        missing = []
        for name, default in PROFILE_DEFAULTS.items():
            if getattr(self, name) is None:
                object.__setattr__(self, name, default)
                missing.append(name)
        self.defaulted = tuple(missing)

    def supplied(self) -> Dict[str, Any]:
        """The fields the caller supplied (not defaulted), for records and replay."""
        return {k: getattr(self, k) for k in PROFILE_DEFAULTS if k not in self.defaulted}

    def to_dict(self) -> Dict[str, Any]:
        """Every field, with ``defaulted`` listing the ones the caller did not supply."""
        out = {k: getattr(self, k) for k in PROFILE_DEFAULTS}
        out["defaulted"] = list(self.defaulted)
        return out


#: Version tag of the JSON shape produced by :meth:`ComplianceResult.to_dict`.
VERDICT_SCHEMA = "regulog.verdict/v1"

#: The values ``ComplianceResult.verdict`` can take.
VERDICTS = ("released", "blocked", "escalated", "refused")


@dataclass
class ComplianceResult:
    """The verdict and its evidence for a single verification.

    ``compliant`` is the binary verdict; ``verdict`` says what the gate does:

    * ``released``  no violation, and the rule set covered the request;
    * ``blocked``   at least one rule fired (see ``violations``);
    * ``escalated`` no rule fired, but the verifier cannot vouch for the
      request (no rules evaluated, or no rule covering the product), so a
      human must review it. ``compliant`` is ``False``: the gate fails closed;
    * ``refused``   two engines ran and disagreed.

    Regulation IDs are reported at three levels:

    * ``regulations_retrieved``  returned by retrieval (empty when the caller
      passed regulations directly);
    * ``regulations_considered`` evaluated by the rule engine;
    * ``regulations_cited``      behind a rule that fired. Each violation
      carries its own ``regulation_ids``.

    ``profile_defaults`` lists the client-profile fields that were not
    supplied and took a default value; a rule that depends on one escalates
    rather than releasing.

    ``engines_run`` lists the engines that evaluated the request.
    ``engines_consistent`` is ``True``/``False`` only when two or more
    engines ran; with a single engine it is ``None`` (nothing to agree with).
    """

    compliant: bool
    verdict: str = ""
    violations: List[Dict[str, Any]] = field(default_factory=list)
    principle_assessments: List[Any] = field(default_factory=list)
    escalation_required: bool = False
    escalation_reasons: List[str] = field(default_factory=list)
    regulations_cited: List[str] = field(default_factory=list)
    regulations_considered: List[str] = field(default_factory=list)
    regulations_retrieved: List[str] = field(default_factory=list)
    derivation_steps: List[Dict[str, Any]] = field(default_factory=list)
    audit_trail: List[str] = field(default_factory=list)
    engines_run: List[str] = field(default_factory=list)
    engines_consistent: Optional[bool] = None
    proof_id: str = ""
    verification_time_ms: int = 0
    #: Client-profile fields that were not supplied and took a default (issue #52).
    profile_defaults: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.verdict:
            if self.compliant:
                self.verdict = "released"
            elif self.escalation_required and not self.violations:
                self.verdict = "escalated"
            else:
                self.verdict = "blocked"

    def to_dict(self) -> Dict[str, Any]:
        """The stable JSON shape (``schema: regulog.verdict/v1``)."""
        out: Dict[str, Any] = {"schema": VERDICT_SCHEMA}
        out.update(asdict(self))
        return out


__all__ = ["ClientProfile", "ComplianceResult", "PROFILE_DEFAULTS", "VERDICT_SCHEMA", "VERDICTS"]
