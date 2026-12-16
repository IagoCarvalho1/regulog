"""``regulog init`` scaffolds expected files."""

from __future__ import annotations

import os
from pathlib import Path

from typer.testing import CliRunner

from regulog_cli.app import app


def test_init_creates_expected_files(runner: CliRunner, tmp_path: Path) -> None:
    cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        result = runner.invoke(app, ["init", "test-proj"])
        assert result.exit_code == 0, result.stdout + (result.stderr or "")
    finally:
        os.chdir(cwd)

    target = tmp_path / "test-proj"
    assert target.exists()
    assert (target / "pyproject.toml").exists()
    assert (target / "README.md").exists()
    assert (target / "rules" / "sample-pack.json").exists()
    assert (target / "scenarios" / "example.py").exists()


def test_init_refuses_existing_dir(runner: CliRunner, tmp_path: Path) -> None:
    cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        existing = tmp_path / "already-here"
        existing.mkdir()
        (existing / "x.txt").write_text("x")
        result = runner.invoke(app, ["init", "already-here"])
        assert result.exit_code == 2
    finally:
        os.chdir(cwd)


def test_init_force_overwrites(runner: CliRunner, tmp_path: Path) -> None:
    cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        existing = tmp_path / "force-test"
        existing.mkdir()
        (existing / "x.txt").write_text("x")
        result = runner.invoke(app, ["init", "force-test", "--force"])
        assert result.exit_code == 0
    finally:
        os.chdir(cwd)
