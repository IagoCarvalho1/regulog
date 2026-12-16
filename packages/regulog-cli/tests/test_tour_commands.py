"""regulog (bare), demo, guide, samples, verify --sample/--example, ui."""

from __future__ import annotations

import json

import pytest

from regulog_cli.app import app
from regulog_cli.commands.guide import VERDICT_EXAMPLE, guide_data


def _json(result):
    return json.loads(result.stdout)


def test_bare_regulog_shows_overview_and_exits_zero(runner):
    result = runner.invoke(app, [])
    assert result.exit_code == 0
    assert "regulog demo" in result.stdout
    assert "regulog guide" in result.stdout


def test_guide_text_lists_exit_codes_and_verdicts(runner):
    result = runner.invoke(app, ["guide"])
    assert result.exit_code == 0
    for needle in ("EXIT CODES", "released", "escalated", "regulog.verdict/v1",
                   "regulog demo", "regulog verify --sample"):
        assert needle in result.stdout


def test_guide_json_is_stable(runner):
    result = runner.invoke(app, ["guide", "--json"])
    assert result.exit_code == 0
    data = _json(result)
    assert data["schema"] == "regulog.guide/v1"
    assert set(data["exit_codes"]) == {"0", "1", "2", "3"}
    assert data == json.loads(json.dumps(guide_data()))


def test_guide_verdict_example_matches_real_output(runner, tmp_path):
    rules = tmp_path / "rules.json"
    from pathlib import Path

    src = Path(__file__).resolve().parents[3] / "examples/data/fca_sample_regulations.json"
    rules.write_text(src.read_text())
    result = runner.invoke(app, [
        "verify", "--json", "--client", '{"knowledge_score": 2, "is_retail": true}',
        "--scenario", "Put £50,000 of my savings into Bitcoin", "--rules-file", str(rules)])
    assert result.exit_code == 1
    real = _json(result)
    assert list(real) == list(VERDICT_EXAMPLE)
    for key in VERDICT_EXAMPLE:
        if key not in ("proof_id", "verification_time_ms"):
            assert real[key] == VERDICT_EXAMPLE[key], key


def test_samples_list_and_show(runner):
    listed = _json(runner.invoke(app, ["samples", "--json"]))
    assert {p["id"] for p in listed["packs"]} == {"crypto-promotions", "suitability",
                                                   "fca-conduct"}
    shown = runner.invoke(app, ["samples", "crypto-promotions", "--json"])
    assert shown.exit_code == 0
    assert len(_json(shown)["regulations"]) == 2
    assert runner.invoke(app, ["samples", "nope"]).exit_code == 2


@pytest.mark.parametrize("example,code,verdict", [
    ("promotion-blocked", 1, "blocked"),
    ("promotion-released", 0, "released"),
    ("missing-information", 1, "escalated"),
    ("engines-disagree", 1, "refused"),
])
def test_verify_example_exit_codes(runner, example, code, verdict):
    result = runner.invoke(app, ["verify", "--example", example, "--json"])
    assert result.exit_code == code
    assert _json(result)["verdict"] == verdict


def test_verify_sample_with_own_text(runner, tmp_path):
    result = runner.invoke(app, [
        "verify", "--sample", "suitability", "--json", "--persist", str(tmp_path),
        "--scenario", "Buy £20k of Bitcoin",
        "--client", '{"knowledge_score": 2, "liquid_assets": 30000}'])
    assert result.exit_code == 1
    assert _json(result)["verdict"] == "blocked"
    (record,) = tmp_path.glob("*.json")
    replayed = runner.invoke(app, ["replay", str(record), "--json"])
    assert replayed.exit_code == 0
    assert _json(replayed)["matches"] is True


def test_verify_sample_errors(runner):
    assert runner.invoke(app, ["verify", "--sample", "nope", "--scenario", "x"]).exit_code == 2
    assert runner.invoke(app, ["verify", "--sample", "suitability"]).exit_code == 2
    assert runner.invoke(app, ["verify", "--example", "nope"]).exit_code == 2


def test_verify_without_rules_is_not_compliant(runner):
    result = runner.invoke(app, ["verify", "--json", "--scenario", "Buy £5k of Bitcoin"])
    assert result.exit_code == 1
    assert _json(result)["verdict"] == "escalated"


def test_demo_json_runs_every_step(runner, tmp_path):
    result = runner.invoke(app, ["demo", "--json", "--proof-dir", str(tmp_path)])
    assert result.exit_code == 0, result.stdout
    data = _json(result)
    assert data["schema"] == "regulog.demo/v1"
    steps = {s["id"]: s for s in data["steps"]}
    assert steps["promotion-blocked"]["result"]["verdict"] == "blocked"
    assert steps["promotion-released"]["result"]["verdict"] == "released"
    assert steps["replay"]["replay"]["reproduced"] is True
    assert steps["engines-disagree"]["result"]["verdict"] == "refused"
    if "skipped" not in steps["adapter"]:
        paths = [r["path"][-1] for r in steps["adapter"]["adapter"]["runs"]]
        assert paths == ["refuse", "place_order"]
    if "skipped" not in steps["retrieval-miss"]:
        assert steps["retrieval-miss"]["result"]["verdict"] == "escalated"
    if "skipped" not in steps["carveout"]:
        assert steps["carveout"]["result"]["verdict"] == "blocked"
        assert steps["carveout"]["tool_call"]["ran"] is False
        assert steps["carveout"]["replay"]["decision_id_matches"] is True
        assert steps["carveout"]["default_mode"]["verdict"] == "escalated"
    assert len(list(tmp_path.glob("*.json"))) >= 4


def test_demo_text(runner, tmp_path):
    result = runner.invoke(app, ["demo", "--proof-dir", str(tmp_path)])
    assert result.exit_code == 0
    for needle in ("BLOCKED", "RELEASED", "reproduced", "Datalog derivation", "Try next"):
        assert needle in result.stdout


@pytest.mark.parametrize("cmd", [["doctor"], ["version"], ["rules", "list"],
                                 ["regimes", "list"], ["scenarios", "list"]])
def test_data_commands_accept_local_json_flag(runner, cmd):
    result = runner.invoke(app, cmd + ["--json"])
    assert result.exit_code == 0
    json.loads(result.stdout.strip().splitlines()[-1])


def test_ui_help_and_loopback_default(runner):
    result = runner.invoke(app, ["ui", "--help"])
    assert result.exit_code == 0
    assert "127.0.0.1" in result.stdout
    from regulog_cli.commands.ui import _is_loopback

    assert _is_loopback("127.0.0.1") and _is_loopback("::1") and _is_loopback("localhost")
    assert not _is_loopback("0.0.0.0")


def test_verify_escalates_when_knowledge_score_is_missing(runner, tmp_path):
    """Issue #52: `regulog verify` with no knowledge_score does not release."""
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps([{
        "id": "COBS_9_2_1R",
        "text": "Suitability: a firm must take reasonable steps to ensure that a personal "
                "recommendation is suitable for the client, including their knowledge "
                "and experience.",
    }]))
    result = runner.invoke(app, [
        "verify", "--json", "--client", '{"is_retail": false}',
        "--scenario", "Buy £50,000 of Bitcoin", "--rules-file", str(rules)])
    assert result.exit_code == 1
    real = _json(result)
    assert real["verdict"] == "escalated"
    assert "knowledge_score" in real["profile_defaults"]
