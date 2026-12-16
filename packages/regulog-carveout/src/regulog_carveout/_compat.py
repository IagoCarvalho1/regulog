"""Import carveout lazily, with an install hint when it is missing.

regulog supports Python 3.9; carveout needs 3.10+. This package installs on
3.9 without carveout, and every entry point that needs carveout goes through
:func:`require_carveout`, which raises :class:`CarveoutUnavailable` (a
:class:`regulog_core.RulePackUnavailable`) with a hint instead of an
``ImportError`` deep in a stack.
"""

from __future__ import annotations

from typing import Any

from regulog_core import RulePackUnavailable

INSTALL_HINT = (
    "install the carveout backend: `uv sync --all-packages --all-extras` in a regulog "
    "checkout, or `pip install 'regulog[carveout]'` (carveout needs Python 3.10+)"
)


class CarveoutUnavailable(RulePackUnavailable):
    """carveout is not installed (or this Python is older than 3.10)."""

    def __init__(self, message: str = "carveout is not installed") -> None:
        super().__init__(message, INSTALL_HINT)


def require_carveout() -> Any:
    """Return the ``carveout`` module, or raise :class:`CarveoutUnavailable`."""
    try:
        import carveout
    except ImportError as exc:  # also SyntaxError-free on 3.9: carveout is not installed there
        raise CarveoutUnavailable() from exc
    return carveout


def carveout_available() -> bool:
    """True when carveout can be imported."""
    try:
        require_carveout()
    except CarveoutUnavailable:
        return False
    return True


__all__ = ["CarveoutUnavailable", "INSTALL_HINT", "carveout_available", "require_carveout"]
