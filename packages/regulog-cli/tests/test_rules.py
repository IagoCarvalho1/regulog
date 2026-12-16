"""``regulog rules`` lifecycle."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from regulog_cli.app import app


def test_rules_list_runs(runner: CliRunner) -> None:
    result = runner.invoke(app, ["rules", "list"])
    assert result.exit_code == 0


def test_rules_list_json(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--json", "rules", "list"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert "count" in payload
    assert "packs" in payload
    assert isinstance(payload["packs"], list)


def test_rules_pack_and_verify_round_trip(runner: CliRunner, tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "regs.json").write_text(
        json.dumps(
            [
                {"id": "X-1", "text": "Rule one"},
                {"id": "X-2", "text": "Rule two"},
            ]
        )
    )

    out = tmp_path / "pack.tar.gz"
    pack_result = runner.invoke(
        app,
        ["--json", "rules", "pack", str(src), "--out", str(out)],
    )
    assert pack_result.exit_code == 0, pack_result.stdout + (pack_result.stderr or "")
    payload = json.loads(pack_result.stdout)
    assert payload["regulations"] == 2
    assert out.exists()

    verify_result = runner.invoke(
        app, ["--json", "rules", "verify", str(out)]
    )
    assert verify_result.exit_code == 0
    verdict = json.loads(verify_result.stdout)
    assert verdict["digest_match"] is True


def test_rules_show_unknown_returns_two(runner: CliRunner) -> None:
    result = runner.invoke(app, ["rules", "show", "does-not-exist"])
    assert result.exit_code == 2


def test_rules_pack_empty_dir_returns_two(runner: CliRunner, tmp_path: Path) -> None:
    src = tmp_path / "empty"
    src.mkdir()
    out = tmp_path / "p.tgz"
    result = runner.invoke(
        app, ["rules", "pack", str(src), "--out", str(out)]
    )
    assert result.exit_code == 2
