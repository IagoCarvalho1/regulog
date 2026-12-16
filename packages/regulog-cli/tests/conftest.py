"""Shared fixtures for regulog-cli tests."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner


@pytest.fixture()
def runner() -> CliRunner:
    """A Typer test runner with stable stream capture.

    Newer click (>=8.2) folds stderr into stdout by default; older versions
    accept ``mix_stderr=False`` to keep them split. We attempt the kwarg but
    fall back to the default constructor for forward compatibility.
    """
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


@pytest.fixture()
def sample_regulations() -> list[dict]:
    """A handful of regulations whose text triggers the legacy verifier rules."""
    return [
        {
            "id": "FCA-COBS-9.2.1",
            "text": "Suitability assessments must consider client knowledge and experience.",
        },
        {
            "id": "FCA-COBS-22.6",
            "text": "Crypto promotions must include risk warnings for retail clients.",
        },
    ]
