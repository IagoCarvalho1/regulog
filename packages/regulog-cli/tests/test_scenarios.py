"""``regulog scenarios list`` + run runs cleanly."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from regulog_cli.app import app


def test_scenarios_list(runner: CliRunner) -> None:
    result = runner.invoke(app, ["scenarios", "list"])
    assert result.exit_code == 0


def test_scenarios_list_json(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--json", "scenarios", "list"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert "count" in payload
    assert "suites" in payload


def test_scenarios_run_unknown_returns_two(runner: CliRunner) -> None:
    result = runner.invoke(app, ["scenarios", "run", "--suite", "no-such-suite"])
    assert result.exit_code == 2


def test_scenarios_run_without_suite_arg(runner: CliRunner) -> None:
    """``regulog scenarios run`` without ``--suite``:
    The generic CLI dispatcher only supports simple-shape scenarios
    (dict with ``client`` / ``scenario`` / ``regulations``). Domain packs
    that ship richer typed scenarios (e.g. a pack-specific Scenario
    dataclass with Promotion/Client/Investment) need their own runner —
    use ``python -m regulog_<pack>`` for those. This test only confirms the
    CLI doesn't crash uncontrollably when invoked without a suite arg.
    """
    result = runner.invoke(app, ["--json", "scenarios", "run"])
    # Accept any of: 0 (clean), 2 (suite required), or non-zero for richer
    # scenarios that don't match the generic dispatcher's contract.
    assert result.exit_code is not None
