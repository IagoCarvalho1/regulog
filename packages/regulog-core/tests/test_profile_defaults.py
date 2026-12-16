"""Issue #52: a client-profile default is not evidence.

A field the caller did not supply takes a default and is reported in
``profile_defaults``. When a rule that could fire depends on it, the request
is escalated instead of being decided on the default.
"""

from __future__ import annotations

import pytest

from regulog_core import ClientProfile, ComplianceVerifier
from regulog_core import samples
from regulog_core.samples import tour

SUITABILITY = {
    "id": "COBS_9_2_1R",
    "text": "Suitability: a firm must take reasonable steps to ensure that a personal "
            "recommendation is suitable for the client, including their knowledge and "
            "experience.",
}


def test_profile_records_defaulted_fields():
    p = ClientProfile(is_retail=False)
    assert p.knowledge_score == 3  # the value is still filled in
    assert set(p.defaulted) == {"knowledge_score", "liquid_assets", "age", "risk_tolerance"}
    assert p.supplied() == {"is_retail": False}
    assert ClientProfile(knowledge_score=None).defaulted[0] == "knowledge_score"
    full = ClientProfile(knowledge_score=4, liquid_assets=1, age=40,
                         risk_tolerance="low", is_retail=True)
    assert full.defaulted == ()


@pytest.mark.asyncio
async def test_missing_knowledge_score_escalates_a_high_risk_request():
    result = await ComplianceVerifier().verify(
        scenario="Buy £50,000 of Bitcoin",
        client_profile=ClientProfile(is_retail=False),
        regulations=[SUITABILITY],
    )
    assert result.verdict == "escalated"
    assert result.compliant is False
    assert "knowledge_score" in result.profile_defaults
    assert any("'knowledge_score' was not supplied" in r for r in result.escalation_reasons)


@pytest.mark.asyncio
async def test_supplied_knowledge_score_is_decided():
    result = await ComplianceVerifier().verify(
        scenario="Buy £50,000 of Bitcoin",
        client_profile=ClientProfile(is_retail=False, knowledge_score=4),
        regulations=[SUITABILITY],
    )
    assert not any("knowledge_score" in r for r in result.escalation_reasons)
    assert "knowledge_score" not in result.profile_defaults


@pytest.mark.asyncio
async def test_low_risk_request_does_not_need_knowledge():
    result = await ComplianceVerifier().verify(
        scenario="Put £5,000 into a government bond fund",
        client_profile=ClientProfile(is_retail=True),
        regulations=[SUITABILITY],
    )
    assert not any("knowledge_score" in r for r in result.escalation_reasons)


def test_sample_suitability_pack_escalates_on_missing_knowledge():
    result = samples.evaluate("suitability", "Buy £20,000 of Bitcoin",
                              ClientProfile(liquid_assets=100_000, risk_tolerance="high"))
    assert result.verdict == "escalated", result.to_dict()
    assert "knowledge_score" in result.profile_defaults


def test_sample_record_replays_with_defaulted_profile():
    out = tour.run_request("suitability", "Buy £20,000 of Bitcoin",
                              {"liquid_assets": 100_000, "risk_tolerance": "high"})
    assert out["record"]["inputs"]["client_profile"] == {"liquid_assets": 100_000,
                                                         "risk_tolerance": "high"}
    assert samples.replay(out["record"])["reproduced"] is True
