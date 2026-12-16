"""``regulog scenarios`` — list + run installed scenario suites.

Suites declare themselves on the ``regulog.scenario_suites`` entry-point
group and resolve to a callable that returns an iterable of scenario
dicts (each with at least ``client``, ``scenario``, optional
``regulations``).
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable as _IterableABC
from dataclasses import asdict, is_dataclass
from typing import Any, Dict, List, Optional

import typer
from rich.table import Table

from regulog_cli.shared import (
    JSON_OPTION,
    EXIT_INVALID_INPUT,
    exit_with,
    print_json,
    print_rich,
)
from regulog_cli.shared.discovery import discover_scenario_suites


app = typer.Typer(name="scenarios", help="Run scenario suites.", no_args_is_help=True)


@app.command("list")
def list_suites(ctx: typer.Context, json_flag: bool = JSON_OPTION) -> None:
    """List every registered scenario suite."""
    json_output = json_flag or bool(ctx.obj and ctx.obj.get("settings") and ctx.obj["settings"].json_output)
    suites = discover_scenario_suites()
    payload = {"count": len(suites), "suites": sorted(suites.keys())}
    if json_output:
        print_json(payload)
        return
    table = Table(title="regulog scenarios list", show_header=True, header_style="bold")
    table.add_column("suite id")
    if not suites:
        table.add_row("(none registered)")
    else:
        for s in payload["suites"]:
            table.add_row(s)
    print_rich(table)


def _scenario_to_dict(sc: Any) -> Dict[str, Any]:
    """Normalise a domain pack's scenario into the dict shape the CLI expects.

    Domain packs return either dicts (simple suites) or dataclass instances
    (richer typed scenarios, e.g. a pack-specific ``Scenario`` dataclass). This shim
    lets one CLI work with both.
    """
    if isinstance(sc, dict):
        return sc
    if is_dataclass(sc):
        return asdict(sc)
    # Fallback: best-effort attribute scrape
    return {k: getattr(sc, k) for k in dir(sc) if not k.startswith("_")}


def _run_one(scenario: Dict[str, Any]) -> Dict[str, Any]:
    from regulog_core import ClientProfile, ComplianceVerifier

    client = scenario.get("client") or {}
    if isinstance(client, dict):
        client_profile = ClientProfile(**client)
    else:
        client_profile = client
    verifier = ComplianceVerifier()

    async def _go() -> Any:
        return await verifier.verify(
            scenario=scenario.get("scenario", "") or scenario.get("text", ""),
            client_profile=client_profile,
            domain=scenario.get("domain", "financial_services"),
            regulations=scenario.get("regulations") or [],
        )

    result = asyncio.run(_go())
    try:
        return asdict(result)
    except TypeError:
        return dict(result)


@app.command("run")
def run(
    ctx: typer.Context,
    json_flag: bool = JSON_OPTION,
    suite: Optional[str] = typer.Option(None, "--suite", help="Suite id (omit to run all)."),
) -> None:
    """Invoke a suite's factory and run each scenario through ComplianceVerifier."""
    json_output = json_flag or bool(ctx.obj and ctx.obj.get("settings") and ctx.obj["settings"].json_output)
    suites = discover_scenario_suites()
    if suite is not None:
        if suite not in suites:
            exit_with(
                EXIT_INVALID_INPUT,
                f"[red]error[/red]: scenario suite {suite!r} not registered. "
                f"Available: {sorted(suites) or '(none)'}",
            )
        chosen = {suite: suites[suite]}
    else:
        chosen = suites

    summaries: List[Dict[str, Any]] = []
    for suite_id, factory in chosen.items():
        scenarios = factory()
        if not isinstance(scenarios, _IterableABC):
            exit_with(
                EXIT_INVALID_INPUT,
                f"[red]error[/red]: suite {suite_id!r} did not return an iterable",
            )
        passed = 0
        failed = 0
        for sc in scenarios:
            sc_dict = _scenario_to_dict(sc)
            verdict = _run_one(sc_dict)
            expected = sc_dict.get("expected_aggregate_compliant",
                                   sc_dict.get("expect_compliant"))
            actual = verdict.get("compliant")
            if expected is None:
                ok = bool(actual)
            else:
                ok = bool(expected) == bool(actual)
            if ok:
                passed += 1
            else:
                failed += 1
        summaries.append({"suite": suite_id, "passed": passed, "failed": failed})

    payload = {"results": summaries}
    if json_output:
        print_json(payload)
        return
    table = Table(title="regulog scenarios run", show_header=True, header_style="bold")
    table.add_column("suite")
    table.add_column("passed")
    table.add_column("failed")
    if not summaries:
        table.add_row("(none)", "0", "0")
    for r in summaries:
        table.add_row(str(r["suite"]), str(r["passed"]), str(r["failed"]))
    print_rich(table)


__all__ = ["app"]
