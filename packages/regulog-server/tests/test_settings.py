"""ServerSettings — env-driven configuration."""

from __future__ import annotations

import os

import pytest

from regulog_server.settings import ServerSettings


def test_defaults():
    s = ServerSettings()
    assert s.bind_host == "0.0.0.0"
    assert s.bind_port == 8080


def test_env_override(monkeypatch):
    monkeypatch.setenv("REGULOG_SERVER_BIND_PORT", "9090")
    monkeypatch.setenv("REGULOG_SERVER_BIND_HOST", "127.0.0.1")
    s = ServerSettings()
    assert s.bind_port == 9090
    assert s.bind_host == "127.0.0.1"


def test_proof_store_env(monkeypatch, tmp_path):
    monkeypatch.setenv("REGULOG_SERVER_PROOF_STORE", f"fs://{tmp_path}/p")
    s = ServerSettings()
    assert s.proof_store.startswith("fs://")
