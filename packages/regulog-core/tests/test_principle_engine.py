"""Unit tests for PrincipleAssessor."""

import pytest

from regulog_core.principle_engine import PrincipleAssessor
from regulog_core.types import (
    ClusterAssessment,
    ExemplarCluster,
    JurisdictionType,
    Principle,
)


# A tiny deterministic embedder for testing: each word maps to a one-hot vector.
_VOCAB = {
    "fees": [1.0, 0.0, 0.0, 0.0],
    "transparent": [1.0, 0.0, 0.0, 0.0],
    "buried": [0.0, 1.0, 0.0, 0.0],
    "hidden": [0.0, 1.0, 0.0, 0.0],
    "risks": [0.0, 0.0, 1.0, 0.0],
    "balanced": [0.0, 0.0, 1.0, 0.0],
    "upside": [0.0, 0.0, 0.0, 1.0],
    "omitted": [0.0, 0.0, 0.0, 1.0],
}


def _test_embed(text: str):
    vec = [0.0, 0.0, 0.0, 0.0]
    count = 0
    for word in text.lower().split():
        if word in _VOCAB:
            for i, v in enumerate(_VOCAB[word]):
                vec[i] += v
            count += 1
    if count == 0:
        return vec
    return [v / count for v in vec]


def _make_principle() -> Principle:
    return Principle(
        principle_id="TEST_FAIR",
        text="Financial promotions must be fair, clear and not misleading",
        jurisdiction="uk_fca",
        jurisdiction_type=JurisdictionType.PRINCIPLE_BASED,
        clusters=[
            ExemplarCluster(
                cluster_id="fee_clarity",
                name="Fee clarity",
                positive_exemplars=["fees transparent"],
                negative_exemplars=["fees buried hidden"],
                weight=0.5,
            ),
            ExemplarCluster(
                cluster_id="risk_balance",
                name="Risk balance",
                positive_exemplars=["risks balanced"],
                negative_exemplars=["upside omitted"],
                weight=0.5,
            ),
        ],
        escalation_threshold=0.6,
        source="FCA_TEST",
    )


def test_high_confidence_when_close_to_positive_exemplars():
    principle = _make_principle()
    assessor = PrincipleAssessor([principle], embedder=_test_embed)
    assessments = assessor.assess("fees transparent risks balanced")

    assert len(assessments) == 1
    a = assessments[0]
    assert a.principle_id == "TEST_FAIR"
    assert a.confidence_score > 0.5
    assert a.escalation_required is False
    assert len(a.cluster_assessments) == 2
    for ca in a.cluster_assessments:
        assert ca.confidence_score > 0.5


def test_escalation_when_close_to_negative_exemplars():
    principle = _make_principle()
    assessor = PrincipleAssessor([principle], embedder=_test_embed)
    assessments = assessor.assess("fees buried upside omitted")

    a = assessments[0]
    assert a.confidence_score < 0.6
    assert a.escalation_required is True
    assert a.human_review_reason is not None
    assert "below threshold" in a.human_review_reason


def test_mixed_cluster_scores_weighted_correctly():
    principle = _make_principle()
    assessor = PrincipleAssessor([principle], embedder=_test_embed)
    # One cluster positive, one cluster negative
    assessments = assessor.assess("fees transparent upside omitted")

    a = assessments[0]
    fee_ca = next(c for c in a.cluster_assessments if c.cluster_id == "fee_clarity")
    risk_ca = next(c for c in a.cluster_assessments if c.cluster_id == "risk_balance")

    assert fee_ca.confidence_score > 0.5
    assert risk_ca.confidence_score < 0.5
    # Overall should be ~0.5 with equal weights
    assert abs(a.confidence_score - 0.5) < 0.1


def test_no_embedder_raises():
    principle = _make_principle()
    assessor = PrincipleAssessor([principle], embedder=None)
    with pytest.raises(RuntimeError, match="embedder"):
        assessor.assess("any text")


def test_cluster_auditability():
    principle = _make_principle()
    assessor = PrincipleAssessor([principle], embedder=_test_embed)
    assessments = assessor.assess("fees transparent risks balanced")

    ca: ClusterAssessment = assessments[0].cluster_assessments[0]
    assert ca.cluster_id
    assert ca.name
    assert 0.0 <= ca.confidence_score <= 1.0
    assert ca.avg_positive_sim >= 0.0
    assert ca.avg_negative_sim >= 0.0
    assert ca.exemplars_matched > 0
