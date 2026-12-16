"""The meta-package exposes a version string and nothing else."""

from __future__ import annotations

import regulog


def test_version_is_declared() -> None:
    assert regulog.__version__ == "0.3.0"


def test_all_only_lists_version() -> None:
    assert regulog.__all__ == ["__version__"]


def test_module_has_docstring() -> None:
    """The docstring is the user-facing documentation for this empty package."""
    assert regulog.__doc__ is not None
    assert "meta-package" in regulog.__doc__
    assert "regulog-core" in regulog.__doc__
