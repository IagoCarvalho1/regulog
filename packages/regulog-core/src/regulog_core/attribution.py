"""Counterfactual attribution for principle assessments.

Given a :class:`PrincipleAssessment` produced by :class:`PrincipleAssessor`,
this module answers two questions a regulator might ask:

1. *Which exemplar contributed the most to this score?* — per-exemplar
   contribution via leave-one-out.
2. *What would the score be if I removed this exemplar?* — counterfactual
   confidence delta.

The contributions are exact under the assessor's averaging definition
(``avg_pos - avg_neg`` then sigmoid then weighted mean), so the predicted
delta should match the actual delta when the exemplar is removed. Phase 3
verifies this faithfulness on a held-out sample.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from regulog_core.principle_engine import _cosine_sim, _sigmoid
from regulog_core.types import (
    ExemplarCluster,
    Principle,
)


@dataclass
class ExemplarContribution:
    """One exemplar's marginal effect on the principle's overall confidence."""

    cluster_id: str
    exemplar_text: str
    polarity: str  # "positive" or "negative"
    counterfactual_overall: float  # overall confidence if this exemplar were removed
    delta: float  # signed change ``original_overall - counterfactual_overall``
    cluster_delta: float  # signed change in this cluster's confidence


@dataclass
class AttributionReport:
    principle_id: str
    original_overall: float
    contributions: List[ExemplarContribution] = field(default_factory=list)

    def top_k(self, k: int = 5, by: str = "abs_delta") -> List[ExemplarContribution]:
        key_fn = {
            "abs_delta": lambda c: abs(c.delta),
            "delta": lambda c: c.delta,
            "abs_cluster_delta": lambda c: abs(c.cluster_delta),
        }[by]
        return sorted(self.contributions, key=key_fn, reverse=True)[:k]


def _cluster_confidence(
    cluster: ExemplarCluster,
    input_embedding: List[float],
    embedder: Callable[[str], List[float]],
    *,
    skip_positive: Optional[int] = None,
    skip_negative: Optional[int] = None,
) -> Tuple[float, float, float]:
    """Return (cluster_confidence, avg_pos, avg_neg) optionally with one exemplar removed."""
    pos_sims = [
        _cosine_sim(input_embedding, embedder(ex))
        for i, ex in enumerate(cluster.positive_exemplars)
        if skip_positive is None or i != skip_positive
    ]
    neg_sims = [
        _cosine_sim(input_embedding, embedder(ex))
        for i, ex in enumerate(cluster.negative_exemplars)
        if skip_negative is None or i != skip_negative
    ]
    avg_pos = sum(pos_sims) / len(pos_sims) if pos_sims else 0.0
    avg_neg = sum(neg_sims) / len(neg_sims) if neg_sims else 0.0
    return _sigmoid(avg_pos - avg_neg), avg_pos, avg_neg


def _principle_confidence_with_clusters(
    principle: Principle,
    cluster_confidences: Dict[str, float],
) -> float:
    total_w = sum(c.weight for c in principle.clusters) or 1.0
    return sum(cluster_confidences[c.cluster_id] * c.weight for c in principle.clusters) / total_w


def explain(
    principle: Principle,
    input_text: str,
    embedder: Callable[[str], List[float]],
) -> AttributionReport:
    """Compute exact per-exemplar counterfactual contributions."""
    input_embedding = embedder(input_text)
    # Original per-cluster confidences.
    cluster_confidence: Dict[str, float] = {}
    for cluster in principle.clusters:
        conf, _, _ = _cluster_confidence(cluster, input_embedding, embedder)
        cluster_confidence[cluster.cluster_id] = conf
    original_overall = _principle_confidence_with_clusters(principle, cluster_confidence)

    contributions: List[ExemplarContribution] = []
    for cluster in principle.clusters:
        original_cluster_conf = cluster_confidence[cluster.cluster_id]

        for i, ex in enumerate(cluster.positive_exemplars):
            new_conf, _, _ = _cluster_confidence(
                cluster, input_embedding, embedder, skip_positive=i
            )
            cf_clusters = dict(cluster_confidence)
            cf_clusters[cluster.cluster_id] = new_conf
            cf_overall = _principle_confidence_with_clusters(principle, cf_clusters)
            contributions.append(
                ExemplarContribution(
                    cluster_id=cluster.cluster_id,
                    exemplar_text=ex,
                    polarity="positive",
                    counterfactual_overall=cf_overall,
                    delta=original_overall - cf_overall,
                    cluster_delta=original_cluster_conf - new_conf,
                )
            )

        for i, ex in enumerate(cluster.negative_exemplars):
            new_conf, _, _ = _cluster_confidence(
                cluster, input_embedding, embedder, skip_negative=i
            )
            cf_clusters = dict(cluster_confidence)
            cf_clusters[cluster.cluster_id] = new_conf
            cf_overall = _principle_confidence_with_clusters(principle, cf_clusters)
            contributions.append(
                ExemplarContribution(
                    cluster_id=cluster.cluster_id,
                    exemplar_text=ex,
                    polarity="negative",
                    counterfactual_overall=cf_overall,
                    delta=original_overall - cf_overall,
                    cluster_delta=original_cluster_conf - new_conf,
                )
            )

    return AttributionReport(
        principle_id=principle.principle_id,
        original_overall=original_overall,
        contributions=contributions,
    )


__all__ = ["AttributionReport", "ExemplarContribution", "explain"]
