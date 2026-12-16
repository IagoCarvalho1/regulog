"""Faithfulness tests for counterfactual attribution.

The predicted-delta from leave-one-out should match the *actual* delta when
the exemplar is removed from the principle and the assessor is re-run.
"""

from __future__ import annotations

from typing import Callable, List

import pytest

from regulog_core.attribution import explain
from regulog_core.principle_engine import PrincipleAssessor
from regulog_core.types import ExemplarCluster, JurisdictionType, Principle


def _toy_embedder() -> Callable[[str], List[float]]:
    vocab = {
        "transparent": [1.0, 0.0, 0.0, 0.0],
        "hidden": [0.0, 1.0, 0.0, 0.0],
        "balanced": [0.0, 0.0, 1.0, 0.0],
        "misleading": [0.0, 0.0, 0.0, 1.0],
    }

    def embed(text: str) -> List[float]:
        vec = [0.0, 0.0, 0.0, 0.0]
        for tok in text.lower().split():
            v = vocab.get(tok)
            if v is None:
                continue
            for i in range(4):
                vec[i] += v[i]
        return vec

    return embed


def _toy_principle() -> Principle:
    return Principle(
        principle_id="TOY",
        text="Toy principle",
        jurisdiction="UK",
        jurisdiction_type=JurisdictionType.PRINCIPLE_BASED,
        clusters=[
            ExemplarCluster(
                cluster_id="A",
                name="Clarity",
                positive_exemplars=["transparent fees", "transparent costs"],
                negative_exemplars=["hidden fees", "hidden costs"],
                weight=0.5,
            ),
            ExemplarCluster(
                cluster_id="B",
                name="Fairness",
                positive_exemplars=["balanced view", "balanced presentation"],
                negative_exemplars=["misleading claims", "misleading offer"],
                weight=0.5,
            ),
        ],
        escalation_threshold=0.5,
        source="TOY/1",
    )


def test_attribution_faithfulness() -> None:
    """Counterfactual overall score must match actually-removed score."""
    principle = _toy_principle()
    embed = _toy_embedder()
    text = "transparent balanced offer"

    report = explain(principle, text, embed)

    for contrib in report.contributions:
        # Build a copy of the principle with that exemplar dropped.
        new_clusters = []
        for cluster in principle.clusters:
            if cluster.cluster_id != contrib.cluster_id:
                new_clusters.append(cluster)
                continue
            if contrib.polarity == "positive":
                pos = [e for e in cluster.positive_exemplars if e != contrib.exemplar_text]
                neg = list(cluster.negative_exemplars)
            else:
                pos = list(cluster.positive_exemplars)
                neg = [e for e in cluster.negative_exemplars if e != contrib.exemplar_text]
            new_clusters.append(
                ExemplarCluster(
                    cluster_id=cluster.cluster_id,
                    name=cluster.name,
                    positive_exemplars=pos,
                    negative_exemplars=neg,
                    weight=cluster.weight,
                )
            )
        modified = Principle(
            principle_id=principle.principle_id,
            text=principle.text,
            jurisdiction=principle.jurisdiction,
            jurisdiction_type=principle.jurisdiction_type,
            clusters=new_clusters,
            escalation_threshold=principle.escalation_threshold,
            source=principle.source,
        )
        assessor = PrincipleAssessor([modified], embedder=embed)
        result = assessor.assess(text)[0]
        assert abs(result.confidence_score - contrib.counterfactual_overall) < 1e-9


def test_attribution_top_k() -> None:
    principle = _toy_principle()
    report = explain(principle, "transparent balanced offer", _toy_embedder())
    top = report.top_k(k=2, by="abs_delta")
    assert len(top) == 2
    assert abs(top[0].delta) >= abs(top[1].delta)
