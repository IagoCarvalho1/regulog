"""Client profile + compliance result types.

Both are framework-agnostic dataclasses — every adapter, framework
integration, and storage backend in the regulog toolkit consumes / produces
them as the canonical wire shapes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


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


@dataclass
class ComplianceResult:
    """The verdict + evidence for a single verification.

    ``compliant`` is the binary verdict; ``violations`` is the list of
    violation dicts emitted by the Datalog backend; ``regulations_cited``
    is the deduplicated list of regulation IDs whose rules either fired or
    were considered. ``proof_id`` is the stable identifier callers store
    alongside the promotion record.

    ``engines_consistent`` is reserved for dual-engine deployments — the
    in-process default sets it to ``True`` because only one engine ran.
    Production wiring (with Soufflé + Squirrel) updates it to reflect the
    actual consensus check.
    """

    compliant: bool
    violations: List[Dict[str, Any]] = field(default_factory=list)
    principle_assessments: List[Any] = field(default_factory=list)
    escalation_required: bool = False
    regulations_cited: List[str] = field(default_factory=list)
    proof_id: str = ""
    engines_consistent: bool = True
    verification_time_ms: int = 0


__all__ = ["ClientProfile", "ComplianceResult"]
