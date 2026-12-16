"""Cascade assessor: cheap exemplar-cluster filter with LLM-judge fallback.

For each principle, runs the (calibrated) CECA / PrincipleAssessor first.
If the calibrated confidence lies inside an uncertainty band
``[lo, hi]`` (tunable per principle on a dev split), defer to the LLM
judge. Otherwise emit the CECA verdict directly.

Reports back the deferral statistic (fraction of inputs that triggered the
judge) so the paper can quantify the cost-vs-accuracy trade-off.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from regulog_core.calibration import PlattCalibrator
from regulog_core.llm_judge import LLMJudgeAssessor
from regulog_core.principle_engine import PrincipleAssessor
from regulog_core.types import PrincipleAssessment


@dataclass
class CascadeDecision:
    principle_id: str
    used_llm: bool
    primary_confidence: float
    final_confidence: float


@dataclass
class CascadeAssessor:
    """Wraps a CECA primary with an LLM-judge fallback in an uncertainty band."""

    primary: PrincipleAssessor
    fallback: LLMJudgeAssessor
    uncertainty_band: Dict[str, Tuple[float, float]] = field(default_factory=dict)
    default_band: Tuple[float, float] = (0.4, 0.6)
    calibrators: Dict[str, PlattCalibrator] = field(default_factory=dict)
    decisions: List[CascadeDecision] = field(default_factory=list)

    def _calibrate(self, principle_id: str, score: float) -> float:
        cal = self.calibrators.get(principle_id)
        return cal(score) if cal is not None else score

    def assess(self, input_text: str) -> List[PrincipleAssessment]:
        primary_results = self.primary.assess(input_text)
        if not primary_results:
            return primary_results

        finals: List[PrincipleAssessment] = []
        primary_by_id = {a.principle_id: a for a in primary_results}
        for principle in self.primary.principles:
            primary = primary_by_id.get(principle.principle_id)
            if primary is None:
                continue
            calibrated = self._calibrate(principle.principle_id, primary.confidence_score)
            lo, hi = self.uncertainty_band.get(principle.principle_id, self.default_band)
            if lo <= calibrated <= hi:
                fallback_results = self.fallback._assess_one(principle, input_text)
                self.decisions.append(
                    CascadeDecision(
                        principle_id=principle.principle_id,
                        used_llm=True,
                        primary_confidence=primary.confidence_score,
                        final_confidence=fallback_results.confidence_score,
                    )
                )
                finals.append(fallback_results)
            else:
                # Replace raw confidence with calibrated value and recompute escalation.
                escalate = calibrated < principle.escalation_threshold
                self.decisions.append(
                    CascadeDecision(
                        principle_id=principle.principle_id,
                        used_llm=False,
                        primary_confidence=primary.confidence_score,
                        final_confidence=calibrated,
                    )
                )
                finals.append(
                    PrincipleAssessment(
                        principle_id=primary.principle_id,
                        principle_text=primary.principle_text,
                        confidence_score=calibrated,
                        cluster_assessments=primary.cluster_assessments,
                        escalation_required=escalate,
                        human_review_reason=primary.human_review_reason if escalate else None,
                        regulation_id=primary.regulation_id,
                    )
                )
        return finals

    def deferral_rate(self) -> float:
        if not self.decisions:
            return 0.0
        return sum(1 for d in self.decisions if d.used_llm) / len(self.decisions)


__all__ = ["CascadeAssessor", "CascadeDecision"]
