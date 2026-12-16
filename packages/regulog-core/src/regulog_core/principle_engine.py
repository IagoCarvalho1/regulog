"""Principle assessment engine.

Evaluates principle-based regulations using exemplar-cluster semantic
similarity. Each principle is decomposed into sub-concept clusters, each
with positive and negative exemplars. The assessor embeds the input text,
computes cosine similarity against each cluster's exemplars, and aggregates
per-cluster confidence scores into an overall principle confidence.

The embedder is injectable so ``regulog-core`` remains dependency-free.
Callers (e.g. ``regulog-search``) supply a ``sentence-transformers`` or
API-based embedding function.
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional

from regulog_core.types import (
    ClusterAssessment,
    ExemplarCluster,
    Principle,
    PrincipleAssessment,
)


def _cosine_sim(a: List[float], b: List[float]) -> float:
    """Cosine similarity between two vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _sigmoid(x: float) -> float:
    """Map any real value to [0, 1]."""
    try:
        return 1.0 / (1.0 + math.exp(-x))
    except OverflowError:
        return 0.0 if x < 0 else 1.0


class PrincipleAssessor:
    """Assess principle-based regulations via exemplar-cluster similarity.

    Usage::

        assessor = PrincipleAssessor(principles, embedder=my_embed_fn)
        assessments = assessor.assess("The promotion text to evaluate...")
    """

    def __init__(
        self,
        principles: List[Principle],
        embedder: Optional[Callable[[str], List[float]]] = None,
    ) -> None:
        self.principles = principles
        self.embedder = embedder

    def assess(self, input_text: str) -> List[PrincipleAssessment]:
        """Score every principle against *input_text*."""
        if self.embedder is None:
            raise RuntimeError(
                "PrincipleAssessor requires an embedder. "
                "Pass one at construction, e.g. from regulog_search.ZVectorSearchTool."
            )

        if not input_text or not input_text.strip():
            # Empty input: no assessments, no escalation
            return []

        input_embedding = self.embedder(input_text)
        return [self._assess_one(principle, input_embedding) for principle in self.principles]

    def _assess_one(
        self, principle: Principle, input_embedding: List[float]
    ) -> PrincipleAssessment:
        cluster_assessments: List[ClusterAssessment] = []
        total_weight = 0.0
        weighted_confidence = 0.0

        for cluster in principle.clusters:
            assessment = self._assess_cluster(cluster, input_embedding)
            cluster_assessments.append(assessment)
            weighted_confidence += assessment.confidence_score * cluster.weight
            total_weight += cluster.weight

        overall_confidence = (
            weighted_confidence / total_weight if total_weight > 0 else 0.5
        )
        escalation = overall_confidence < principle.escalation_threshold
        reason: Optional[str] = None
        if escalation:
            reason = (
                f"Confidence {overall_confidence:.2f} below threshold "
                f"{principle.escalation_threshold} for {principle.principle_id}"
            )

        return PrincipleAssessment(
            principle_id=principle.principle_id,
            principle_text=principle.text,
            confidence_score=overall_confidence,
            cluster_assessments=cluster_assessments,
            escalation_required=escalation,
            human_review_reason=reason,
            regulation_id=principle.source,
        )

    def _assess_cluster(
        self, cluster: ExemplarCluster, input_embedding: List[float]
    ) -> ClusterAssessment:
        """Score one cluster by averaging exemplar similarities."""
        pos_sims = [
            _cosine_sim(input_embedding, self.embedder(ex))
            for ex in cluster.positive_exemplars
        ]
        neg_sims = [
            _cosine_sim(input_embedding, self.embedder(ex))
            for ex in cluster.negative_exemplars
        ]

        avg_pos = sum(pos_sims) / len(pos_sims) if pos_sims else 0.0
        avg_neg = sum(neg_sims) / len(neg_sims) if neg_sims else 0.0
        confidence = _sigmoid(avg_pos - avg_neg)

        return ClusterAssessment(
            cluster_id=cluster.cluster_id,
            name=cluster.name,
            confidence_score=confidence,
            avg_positive_sim=avg_pos,
            avg_negative_sim=avg_neg,
            exemplars_matched=len(pos_sims) + len(neg_sims),
        )


__all__ = ["PrincipleAssessor"]
