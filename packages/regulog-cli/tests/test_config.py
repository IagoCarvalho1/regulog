"""Layered Pydantic-Settings configuration."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from regulog_cli.config import RegulogSettings, load_settings


def test_defaults() -> None:
    s = RegulogSettings()
    assert s.log_level == "INFO"
    assert s.log_format == "text"
    assert s.proof_store is None
    assert s.json_output is False


def test_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REGULOG_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("REGULOG_LOG_FORMAT", "json")
    s = load_settings()
    assert s.log_level == "DEBUG"
    assert s.log_format == "json"


def test_with_overrides_merges() -> None:
    s = RegulogSettings()
    s2 = s.with_overrides(log_level="DEBUG", json_output=True)
    assert s2.log_level == "DEBUG"
    assert s2.json_output is True
    # Original is untouched.
    assert s.log_level == "INFO"


def test_with_overrides_drops_none() -> None:
    s = RegulogSettings(log_level="DEBUG")
    s2 = s.with_overrides(log_level=None, json_output=True)
    assert s2.log_level == "DEBUG"
    assert s2.json_output is True


def test_explicit_config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = tmp_path / "regulog.toml"
    cfg.write_text('log_level = "WARNING"\nlog_format = "json"\n')
    # Make sure HOME doesn't leak a config file in.
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("REGULOG_LOG_LEVEL", raising=False)
    monkeypatch.delenv("REGULOG_LOG_FORMAT", raising=False)

    cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        s = load_settings(cfg)
    finally:
        os.chdir(cwd)
    assert s.log_level == "WARNING"
    assert s.log_format == "json"
