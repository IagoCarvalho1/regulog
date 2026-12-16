"""Issue #39 acceptance tests on a small carveout pack fixture (tests/fixtures).

* a carveout pack can be selected and decides;
* a carveout refusal (violation, escalate, not_applicable) is never reported as
  compliant by regulog;
* provision citations from carveout appear unchanged in the proof record.
"""

from __future__ import annotations

import json

import carveout
import pytest

from bridge_support import FIXTURES, FIXTURE_PACK, VIOLATING
from regulog_carveout import (
    NOT_APPLICABLE_REASON,
    CarveoutVerifier,
    make_record,
    replay,
)

CORPUS = FIXTURES / "corpus" / "legislation-uk" / "ukpga-2000-8-section-21.jsonl"


def corpus_lines():
    return {json.loads(line)["id"]: json.loads(line) for line in CORPUS.read_text().splitlines()}


def run(facts, require_approved=False, text="", profile=None):
    return CarveoutVerifier(FIXTURE_PACK, facts=facts, extractors=[],
                            require_approved=require_approved).check(text, profile)


def test_violation_is_blocked_with_unchanged_citations():
    result = run(VIOLATING)
    assert result.verdict == "blocked" and result.compliant is False
    (v,) = result.violations
    assert v["rule"] == "fixture.s21.restriction"
    assert result.escalation_reasons == []  # a block is not an escalation
    assert result.carveout["decision_id"] in v["message"]
    assert result.regulations_cited == [
        "legislation-uk:ukpga/2000/8/section/21(1)",
        "legislation-uk:ukpga/2000/8/section/21(1)(a)",
    ]
    source = corpus_lines()
    for p in v["provisions"]:
        stored = source[p["provision_id"]]
        assert p["text"] == stored["text"]          # verbatim, unchanged
        assert p["sha256"] == stored["sha256"]      # hash-pinned
        assert p["source"] == stored["source"]
        assert p["source_url"] == stored["source_url"]
        assert p["sha256_verified"] is True
    # ... and the same, unchanged, in the proof record.
    record = make_record(result)
    rec_v = record["verdict"]["violations"][0]
    assert [p["text"] for p in rec_v["provisions"]] == [
        source[i]["text"] for i in result.regulations_cited]
    assert record["verdict"]["carveout"]["decision"]["findings"][0]["cites"] == [
        {"id": i, "sha256": source[i]["sha256"]} for i in result.regulations_cited]


def test_compliant_is_released():
    result = run({**VIOLATING, "communicator.is_authorised": True})
    assert result.verdict == "released" and result.compliant is True
    assert result.carveout["verdict"] == "compliant"


def test_unknown_fact_escalates_and_names_it():
    facts = dict(VIOLATING)
    del facts["communicator.is_authorised"]
    result = run(facts)
    assert result.verdict == "escalated" and result.compliant is False
    assert result.escalation_required is True
    assert any("unknown facts" in r and "communicator.is_authorised" in r
               for r in result.escalation_reasons)


def test_marked_carve_out_escalates_and_names_it():
    result = run({**VIOLATING, "exemption.claimed": True})
    assert result.verdict == "escalated"
    assert any("carve-outs marked but not encoded" in r and "unencoded-exemption" in r
               for r in result.escalation_reasons)


def test_not_applicable_is_escalated_not_released():
    result = run({**VIOLATING, "comm.subject_matter": "other"})
    assert result.carveout["verdict"] == "not_applicable"
    assert result.verdict == "escalated" and result.compliant is False
    assert result.escalation_reasons[0] == NOT_APPLICABLE_REASON
    assert result.carveout["scope_citations"][0]["provision_id"].endswith("21(1)(a)")


def test_require_approved_default_escalates_a_draft_violation():
    result = run(VIOLATING, require_approved=True)
    assert result.carveout["verdict"] == "escalate"
    assert result.verdict == "escalated"
    assert any("only approved rules count" in r for r in result.escalation_reasons)


def test_bad_facts_fail_closed():
    result = run({**VIOLATING, "no.such.fact": True})
    assert result.verdict == "escalated" and result.compliant is False
    assert "InputError" in result.escalation_reasons[0]
    result = run({**VIOLATING, "comm.in_course_of_business": "yes"})
    assert result.verdict == "escalated"


def test_decision_matches_carveout_directly():
    result = run(VIOLATING)
    direct = carveout.check(carveout.load_pack(FIXTURE_PACK), VIOLATING, require_approved=False)
    assert result.carveout["decision_id"] == direct.decision_id
    assert result.carveout["pack_digest"] == direct.pack_digest
    assert carveout.verify_record(result.carveout["decision"])


def test_replay_reproduces_the_decision_id():
    result = run(VIOLATING)
    report = replay(make_record(result))
    assert report["reproduced"] is True
    assert report["replayed"]["decision_id"] == result.carveout["decision_id"]


def test_replay_detects_a_tampered_record():
    record = make_record(run(VIOLATING))
    record["verdict"]["carveout"]["decision"]["verdict"] = "compliant"
    assert replay(record)["record_intact"] is False
    record = make_record(run(VIOLATING))
    record["inputs"]["supplied"][0][1]["communicator.is_authorised"] = True
    report = replay(record)
    assert report["reproduced"] is False
    assert "decision_id" in report["differences"]


def test_conflicting_sources_leave_the_fact_unknown():
    verifier = CarveoutVerifier(FIXTURE_PACK, facts=VIOLATING, extractors=[],
                                require_approved=False)
    result = verifier.check("", None, facts={"communicator.is_authorised": True})
    assert result.verdict == "escalated"
    conflicts = result.carveout["facts"]["conflicts"]
    assert conflicts[0]["fact"] == "communicator.is_authorised"
    assert "communicator.is_authorised" in result.carveout["facts"]["unknown"]


def test_facts_in_the_scenario_envelope_are_recorded_as_supplied():
    from regulog_carveout import scenario_with_facts

    result = CarveoutVerifier(FIXTURE_PACK, extractors=[], require_approved=False).check(
        scenario_with_facts("a promotion", VIOLATING))
    assert result.verdict == "blocked"
    assert result.carveout["facts"]["supplied"]["comm.form" if False else
                                                "communicator.is_authorised"]["source"] \
        == "call:scenario"


@pytest.mark.asyncio
async def test_async_verify_is_the_drop_in_interface():
    v = CarveoutVerifier(FIXTURE_PACK, facts=VIOLATING, extractors=[], require_approved=False)
    result = await v.verify(scenario="x", client_profile=None, regulations=[{"id": "R", "text": "t"}])
    assert result.verdict == "blocked"
    assert any("were not used" in line for line in result.audit_trail)
    d = result.to_dict()
    assert d["schema"] == "regulog.verdict/v1" and d["carveout"]["decision_id"]
