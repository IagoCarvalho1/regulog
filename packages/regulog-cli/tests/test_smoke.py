"""Smoke test: every command module imports cleanly."""

from __future__ import annotations

import importlib

import pytest


_MODULES = (
    "regulog_cli",
    "regulog_cli.app",
    "regulog_cli.config",
    "regulog_cli.shared",
    "regulog_cli.shared.discovery",
    "regulog_cli.shared.log",
    "regulog_cli.shared.output",
    "regulog_cli.commands",
    "regulog_cli.commands.verify",
    "regulog_cli.commands.process",
    "regulog_cli.commands.quality",
    "regulog_cli.commands.index",
    "regulog_cli.commands.rules",
    "regulog_cli.commands.replay",
    "regulog_cli.commands.scenarios",
    "regulog_cli.commands.regimes",
    "regulog_cli.commands.init",
    "regulog_cli.commands.doctor",
    "regulog_cli.commands.version",
)


@pytest.mark.parametrize("module_name", _MODULES)
def test_module_imports(module_name: str) -> None:
    importlib.import_module(module_name)


def test_top_level_app_exists() -> None:
    from regulog_cli.app import app, main

    assert app is not None
    assert callable(main)


def test_version_constant() -> None:
    from regulog_cli import __version__

    assert isinstance(__version__, str)
    assert __version__
