"""JSON / rich output helpers + universal exit-code policy.

Every subcommand in regulog-cli routes its terminal output through these
helpers so that the exit-code policy (``0`` success / ``1`` non-compliant /
``2`` invalid input / ``3`` capability missing) is enforced exactly once,
in one place. Tests assert on the constants exported from this module.
"""

from __future__ import annotations

import json
import sys
from typing import Any, NoReturn, Optional

import typer
from rich.console import Console

# ---------------------------------------------------------------------------
# Exit codes (universal)
# ---------------------------------------------------------------------------

EXIT_OK: int = 0
EXIT_NON_COMPLIANT: int = 1
EXIT_INVALID_INPUT: int = 2
EXIT_CAPABILITY_MISSING: int = 3


#: The per-command ``--json`` flag (same effect as the global ``regulog --json``).
JSON_OPTION = typer.Option(False, "--json", help="Emit JSON (same as the global --json).")


# ---------------------------------------------------------------------------
# Console singletons
# ---------------------------------------------------------------------------

_stdout_console: Optional[Console] = None
_stderr_console: Optional[Console] = None


def _stdout() -> Console:
    global _stdout_console
    if _stdout_console is None:
        _stdout_console = Console()
    return _stdout_console


def _stderr() -> Console:
    global _stderr_console
    if _stderr_console is None:
        _stderr_console = Console(stderr=True)
    return _stderr_console


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def print_json(record: Any) -> None:
    """Emit a single JSON record on stdout, newline-terminated.

    Falls back to ``str(value)`` for objects that aren't natively JSON-able
    (e.g. dataclasses surfaced raw); we re-use ``default=str`` to avoid an
    extra import dependency on dataclass utilities.
    """
    sys.stdout.write(json.dumps(record, default=str, sort_keys=False))
    sys.stdout.write("\n")
    sys.stdout.flush()


def print_rich(renderable: Any) -> None:
    """Render a Rich object (table, panel, text) to stdout."""
    _stdout().print(renderable)


def print_stderr(message: str) -> None:
    """Render a plain-text message on stderr."""
    _stderr().print(message)


def exit_with(code: int, message: Optional[str] = None) -> NoReturn:
    """Exit with a stable code, optionally printing a message to stderr."""
    if message:
        print_stderr(message)
    raise SystemExit(code)


__all__ = [
    "JSON_OPTION",
    "EXIT_OK",
    "EXIT_NON_COMPLIANT",
    "EXIT_INVALID_INPUT",
    "EXIT_CAPABILITY_MISSING",
    "exit_with",
    "print_json",
    "print_rich",
    "print_stderr",
]
