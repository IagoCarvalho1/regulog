"""``regulog version`` — print regulog-cli + workspace member versions."""

from __future__ import annotations

import platform
from datetime import datetime, timezone

import typer
from rich.table import Table

from regulog_cli import __version__
from regulog_cli.shared import JSON_OPTION, print_json, print_rich, try_import


_WORKSPACE_MEMBERS = (
    "regulog_core",
    "regulog_search",
    "regulog_runtime",
    "regulog_llm",
    "regulog_pipeline",
    "regulog_integrations",
)


def _module_version(name: str) -> str:
    mod = try_import(name)
    if mod is None:
        return "(not installed)"
    return getattr(mod, "__version__", "(unknown)")


def version(ctx: typer.Context, json_flag: bool = JSON_OPTION) -> None:
    """Print regulog-cli + every importable workspace member version."""
    settings = ctx.obj.get("settings") if ctx.obj else None
    json_output = json_flag or bool(settings and settings.json_output)

    payload = {
        "regulog_cli": __version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "workspace": {name: _module_version(name) for name in _WORKSPACE_MEMBERS},
    }

    if json_output:
        print_json(payload)
        return

    table = Table(title="regulog versions", show_header=True, header_style="bold")
    table.add_column("component")
    table.add_column("version")
    table.add_row("regulog-cli", __version__)
    table.add_row("python", payload["python"])
    for name in _WORKSPACE_MEMBERS:
        table.add_row(name.replace("_", "-"), payload["workspace"][name])
    table.add_row("evaluated_at", payload["evaluated_at"])
    print_rich(table)


__all__ = ["version"]
