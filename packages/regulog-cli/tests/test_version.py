"""``regulog version`` exits 0 and prints versions."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from regulog_cli import __version__
from regulog_cli.app import app


def test_version_runs(runner: CliRunner) -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_version_json(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--json", "version"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["regulog_cli"] == __version__
    assert "python" in payload
    assert "workspace" in payload
    assert "regulog_core" in payload["workspace"]
