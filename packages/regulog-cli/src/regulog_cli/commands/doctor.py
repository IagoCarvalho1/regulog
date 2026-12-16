"""``regulog doctor`` — health check for installed regulog components."""

from __future__ import annotations

import shutil
from typing import Any, Dict, List

import typer
from rich.table import Table

from regulog_cli.shared import JSON_OPTION, print_json, print_rich, try_import
from regulog_cli.shared.discovery import discover_scenario_suites


_WORKSPACE_MEMBERS = (
    "regulog_core",
    "regulog_search",
    "regulog_runtime",
    "regulog_llm",
    "regulog_pipeline",
    "regulog_integrations",
)


def _binary_status(name: str) -> str:
    found = shutil.which(name)
    return found if found else "(not on PATH)"


def doctor(ctx: typer.Context, json_flag: bool = JSON_OPTION) -> None:
    """Print a Rich health-check table summarising the local regulog install."""
    settings = ctx.obj.get("settings") if ctx.obj else None
    json_output = json_flag or bool(settings and settings.json_output)

    workspace: Dict[str, Dict[str, Any]] = {}
    for name in _WORKSPACE_MEMBERS:
        mod = try_import(name)
        workspace[name] = {
            "importable": mod is not None,
            "version": getattr(mod, "__version__", None) if mod is not None else None,
        }

    rule_packs: Dict[str, str] = {}
    rule_packs_count = 0
    core = try_import("regulog_core")
    if core is not None:
        try:
            packs = core.discover_rule_packs()
            rule_packs_count = len(packs)
            rule_packs = {name: "registered" for name in packs}
        except Exception as exc:  # pragma: no cover — defensive
            rule_packs = {"_error": str(exc)}

    suites: List[str] = []
    try:
        suites = sorted(discover_scenario_suites().keys())
    except Exception:  # pragma: no cover — defensive
        suites = []

    binaries = {
        "souffle": _binary_status("souffle"),
        "squirrel": _binary_status("squirrel"),
    }

    payload = {
        "workspace": workspace,
        "rule_packs": {"count": rule_packs_count, "packs": list(rule_packs.keys())},
        "scenario_suites": {"count": len(suites), "suites": suites},
        "binaries": binaries,
    }

    if json_output:
        print_json(payload)
        return

    table = Table(title="regulog doctor", show_header=True, header_style="bold")
    table.add_column("category")
    table.add_column("name")
    table.add_column("status")

    for name, info in workspace.items():
        status = info["version"] if info["importable"] else "(not installed)"
        table.add_row("workspace", name.replace("_", "-"), str(status))

    if rule_packs:
        for pack in rule_packs:
            table.add_row("rule_pack", pack, "registered")
    else:
        table.add_row("rule_pack", "(none)", "0 registered")

    if suites:
        for suite in suites:
            table.add_row("scenario_suite", suite, "registered")
    else:
        table.add_row("scenario_suite", "(none)", "0 registered")

    for binary, status in binaries.items():
        table.add_row("binary", binary, status)

    print_rich(table)


__all__ = ["doctor"]
