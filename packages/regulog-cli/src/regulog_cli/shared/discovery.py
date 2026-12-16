"""Capability gating + entry-point lookup helpers.

A subcommand that needs an optional workspace member (``regulog-pipeline``,
``regulog-search``, ...) calls :func:`require` at the top of its handler.
On import failure the CLI exits with code 3 and prints an actionable
install hint, exactly the contract the surrounding tests assert on.
"""

from __future__ import annotations

import importlib
import sys
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional

import typer

from regulog_cli.shared.output import (
    EXIT_CAPABILITY_MISSING,
    print_stderr,
)


# Mapping from python import name -> distribution name + extras hint.
_DIST_HINTS: Dict[str, tuple[str, str]] = {
    "regulog_search": ("regulog-search", "search"),
    "regulog_pipeline": ("regulog-pipeline", "pipeline"),
    "regulog_runtime": ("regulog-runtime", "runtime"),
    "regulog_llm": ("regulog-llm", "llm"),
    "regulog_integrations": ("regulog-integrations", "integrations"),
}


def try_import(module_name: str) -> Optional[ModuleType]:
    """Return the imported module or ``None`` if it isn't installed."""
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return None


def require(module_name: str, *, install_hint: str = "") -> ModuleType:
    """Lazy-import a workspace member; raise ``typer.Exit(3)`` on failure.

    The ``install_hint`` overrides the auto-derived hint; in practice every
    well-known workspace member already has a hint registered above so most
    callers can omit it.
    """
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        if install_hint:
            hint = install_hint
        elif module_name in _DIST_HINTS:
            dist, extra = _DIST_HINTS[module_name]
            hint = (
                f"install regulog-cli[{extra}] or pip install {dist}"
            )
        else:
            hint = f"install the package providing {module_name!r}"
        print_stderr(
            f"[red]error[/red]: {module_name!r} is not installed — {hint}"
        )
        # Surface the underlying ImportError for debugging in --verbose mode.
        print_stderr(f"[dim]{exc}[/dim]")
        raise typer.Exit(EXIT_CAPABILITY_MISSING)


# ---------------------------------------------------------------------------
# Entry-point helpers
# ---------------------------------------------------------------------------

def _entry_points(group: str) -> List[Any]:
    if sys.version_info >= (3, 10):
        from importlib.metadata import entry_points
        eps = entry_points()
        if hasattr(eps, "select"):
            return list(eps.select(group=group))
        return list(eps.get(group, []))
    try:  # pragma: no cover — fallback for 3.9
        from importlib_metadata import entry_points  # type: ignore[no-redef]
    except ImportError:
        from importlib.metadata import entry_points  # type: ignore[no-redef]
    eps = entry_points()
    if hasattr(eps, "select"):
        return list(eps.select(group=group))
    return list(eps.get(group, []))


def discover_scenario_suites() -> Dict[str, Callable[[], Any]]:
    """Return a mapping ``{suite_id: factory_callable}`` for installed
    scenario suites declared on the ``regulog.scenario_suites`` group.

    The returned callable is the function the entry point resolves to —
    call it with no args to materialise the list of scenarios.
    """
    out: Dict[str, Callable[[], Any]] = {}
    for ep in _entry_points("regulog.scenario_suites"):
        out[ep.name] = ep.load()
    return out


__all__ = [
    "try_import",
    "require",
    "discover_scenario_suites",
]
