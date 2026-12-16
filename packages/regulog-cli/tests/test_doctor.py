"""``regulog doctor`` exits 0 + lists every workspace member."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from regulog_cli.app import app


_WORKSPACE_MEMBERS = (
    "regulog-core",
    "regulog-search",
    "regulog-runtime",
    "regulog-llm",
    "regulog-pipeline",
    "regulog-integrations",
)


def test_doctor_runs(runner: CliRunner) -> None:
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0


def test_doctor_lists_every_member(runner: CliRunner) -> None:
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    for member in _WORKSPACE_MEMBERS:
        assert member in result.stdout


def test_doctor_json_payload(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--json", "doctor"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert "workspace" in payload
    assert "rule_packs" in payload
    assert "scenario_suites" in payload
    assert "binaries" in payload
    workspace_keys = set(payload["workspace"].keys())
    assert {
        "regulog_core",
        "regulog_search",
        "regulog_runtime",
        "regulog_llm",
        "regulog_pipeline",
        "regulog_integrations",
    } <= workspace_keys
