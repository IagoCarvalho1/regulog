"""Capability gating: missing optional dep -> exit 3 + install hint."""

from __future__ import annotations

import builtins
import sys

import pytest
from typer.testing import CliRunner

from regulog_cli.app import app


@pytest.fixture()
def hide_module(monkeypatch: pytest.MonkeyPatch):
    """Cause ``import <module>`` to raise ImportError for the given name."""

    def _hide(name: str) -> None:
        # Drop already-cached module, then patch import.
        for mod in list(sys.modules):
            if mod == name or mod.startswith(name + "."):
                monkeypatch.delitem(sys.modules, mod, raising=False)
        original_import = builtins.__import__

        def fake_import(n: str, globals=None, locals=None, fromlist=(), level=0):
            if n == name or n.startswith(name + "."):
                raise ImportError(f"hidden by test: {n}")
            return original_import(n, globals, locals, fromlist, level)

        monkeypatch.setattr(builtins, "__import__", fake_import)

    return _hide


def test_process_without_pipeline_exits_three(
    runner: CliRunner, hide_module, tmp_path
) -> None:
    hide_module("regulog_pipeline")
    fake_pdf = tmp_path / "fake.pdf"
    fake_pdf.write_bytes(b"%PDF-1.4 mock")

    result = runner.invoke(app, ["process", str(fake_pdf)])
    assert result.exit_code == 3
    stderr = result.stderr or ""
    assert "regulog-pipeline" in stderr
    assert "regulog_pipeline" in stderr or "regulog-pipeline" in stderr


def test_index_without_search_exits_three(
    runner: CliRunner, hide_module, tmp_path
) -> None:
    hide_module("regulog_search")
    inp = tmp_path / "regs.json"
    inp.write_text("[]")
    out = tmp_path / "idx"

    result = runner.invoke(
        app, ["index", "--input", str(inp), "--output", str(out)]
    )
    assert result.exit_code == 3
    stderr = result.stderr or ""
    assert "regulog-search" in stderr or "regulog_search" in stderr


def test_quality_without_pipeline_exits_three(
    runner: CliRunner, hide_module, tmp_path
) -> None:
    hide_module("regulog_pipeline")
    rs = tmp_path / "rs.json"
    rs.write_text('{"rules": []}')

    result = runner.invoke(app, ["quality", str(rs)])
    assert result.exit_code == 3
