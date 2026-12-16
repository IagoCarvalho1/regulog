"""Round-trip: ``regulog verify --persist`` then ``regulog replay``."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from regulog_cli.app import app


def test_replay_round_trip_compliant(
    runner: CliRunner, tmp_path: Path, sample_regulations: list[dict]
) -> None:
    rules_file = tmp_path / "regs.json"
    rules_file.write_text(json.dumps(sample_regulations))
    persist_dir = tmp_path / "proofs"

    verify_result = runner.invoke(
        app,
        [
            "verify",
            "--client",
            json.dumps({"knowledge_score": 5, "is_retail": False}),
            "--scenario",
            "Equity fund",
            "--rules-file",
            str(rules_file),
            "--persist",
            str(persist_dir),
            "--json",
        ],
    )
    assert verify_result.exit_code == 0
    proofs = list(persist_dir.glob("*.json"))
    assert len(proofs) == 1

    replay_result = runner.invoke(
        app, ["replay", str(proofs[0]), "--json"]
    )
    assert replay_result.exit_code == 0
    payload = json.loads(replay_result.stdout)
    assert payload["matches"] is True


def test_replay_round_trip_non_compliant(
    runner: CliRunner, tmp_path: Path, sample_regulations: list[dict]
) -> None:
    rules_file = tmp_path / "regs.json"
    rules_file.write_text(json.dumps(sample_regulations))
    persist_dir = tmp_path / "proofs"

    verify_result = runner.invoke(
        app,
        [
            "verify",
            "--client",
            json.dumps({"knowledge_score": 1, "is_retail": True}),
            "--scenario",
            "I want to invest £50,000 in Bitcoin",
            "--rules-file",
            str(rules_file),
            "--persist",
            str(persist_dir),
            "--json",
        ],
    )
    assert verify_result.exit_code == 1
    proofs = list(persist_dir.glob("*.json"))
    assert len(proofs) == 1

    replay_result = runner.invoke(
        app, ["replay", str(proofs[0]), "--json"]
    )
    # Verdict reproduced (still non-compliant) -> exit 0 from replay (matches=True).
    assert replay_result.exit_code == 0
    payload = json.loads(replay_result.stdout)
    assert payload["matches"] is True
    assert payload["original_verdict_compliant"] is False
    assert payload["replay_verdict_compliant"] is False


def test_replay_missing_proof_returns_two(runner: CliRunner, tmp_path: Path) -> None:
    missing = tmp_path / "no.json"
    result = runner.invoke(app, ["replay", str(missing)])
    assert result.exit_code == 2
