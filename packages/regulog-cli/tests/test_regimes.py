"""``regulog regimes list`` + info."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from regulog_cli.app import app


def test_regimes_list(runner: CliRunner) -> None:
    result = runner.invoke(app, ["regimes", "list"])
    assert result.exit_code == 0


def test_regimes_list_json(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--json", "regimes", "list"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert "count" in payload
    assert "regimes" in payload


def test_regimes_info_unknown_returns_two(runner: CliRunner) -> None:
    result = runner.invoke(app, ["regimes", "info", "MARS"])
    assert result.exit_code == 2
