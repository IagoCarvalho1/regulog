"""Client profile + compliance result types.

Both are framework-agnostic dataclasses — every adapter, framework
integration, and storage backend in the regulog toolkit consumes / produces
them as the canonical wire shapes.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ClientProfile:
    """The risk profile of a client receiving a recommendation or promotion.

    The default value of ``knowledge_score=3`` (mid-range) is deliberate: it
    is the value most rules treat as the boundary between needing extra
    appropriateness gates and not.
    """

    knowledge_score: int = 3       # 1–5, where 1 is no investment knowledge
    liquid_assets: int = 0          # in the client's currency
    age: int = 35
    risk_tolerance: str = "medium"  # "low" | "medium" | "high"
    is_retail: bool = True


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


__all__ = ["ClientProfile", "ComplianceResult", "VERDICT_SCHEMA", "VERDICTS"]
