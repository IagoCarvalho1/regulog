"""Protocol and reporting artifacts for runtime verification outputs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class ProtocolConstraint:
    """Constraint extracted for an executable policy/protocol artifact."""

    name: str
    category: str
    source: str
    severity: str = "medium"
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "source": self.source,
            "severity": self.severity,
            "details": self.details,
        }


@dataclass
class ArenaMetrics:
    """Arena-oriented metrics for Utility/Security evaluation."""

    utility_score: float
    security_score: float
    negotiation_rounds: int
    cost_estimate: float
    generality_label: str = "single_domain"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "utility_score": round(self.utility_score, 4),
            "security_score": round(self.security_score, 4),
            "negotiation_rounds": self.negotiation_rounds,
            "cost_estimate": round(self.cost_estimate, 6),
            "generality_label": self.generality_label,
        }


@dataclass
class VerificationArtifact:
    """Structured artifact combining protocol constraints, report, and metrics."""

    artifact_version: str
    request_id: str
    protocol_constraints: List[ProtocolConstraint]
    arena_metrics: ArenaMetrics
    report: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "artifact_version": self.artifact_version,
            "request_id": self.request_id,
            "protocol_constraints": [
                constraint.to_dict() for constraint in self.protocol_constraints
            ],
            "arena_metrics": self.arena_metrics.to_dict(),
            "report": self.report,
        }


__all__ = [
    "ProtocolConstraint",
    "ArenaMetrics",
    "VerificationArtifact",
]
