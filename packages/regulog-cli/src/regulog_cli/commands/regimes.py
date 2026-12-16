"""``regulog regimes`` — inspect regulatory regimes derived from rule packs.

Regime metadata is read from each registered rule pack's ``jurisdiction``
field (or equivalent attribute). Until a richer regime registry is added,
this command effectively groups rule packs by jurisdiction.
"""

from __future__ import annotations

from typing import Any, Dict, List

import typer
from rich.table import Table

from regulog_cli.shared import (
    JSON_OPTION,
    EXIT_INVALID_INPUT,
    exit_with,
    print_json,
    print_rich,
)


app = typer.Typer(name="regimes", help="Inspect installed regulatory regimes.", no_args_is_help=True)


def _pack_metadata(pack: Any) -> Dict[str, Any]:
    if isinstance(pack, dict):
        meta = {k: v for k, v in pack.items() if k != "regulations"} | {
            "regulation_count": len(pack.get("regulations", []))
        }
        # Flatten jurisdiction profiles into the metadata for display
        profiles = pack.get("jurisdiction_profiles")
        if profiles:
            meta["jurisdiction_types"] = {
                jid: (getattr(profile, "jurisdiction_type", None) or profile.get("jurisdiction_type"))
                for jid, profile in profiles.items()
            }
        return meta
    out: Dict[str, Any] = {}
    for attr in ("id", "name", "version", "jurisdiction", "description"):
        if hasattr(pack, attr):
            out[attr] = getattr(pack, attr)
    out["regulation_count"] = len(getattr(pack, "regulations", []) or [])
    return out


def _all_regimes() -> Dict[str, List[Dict[str, Any]]]:
    from regulog_core import discover_rule_packs

    out: Dict[str, List[Dict[str, Any]]] = {}
    for name, factory in discover_rule_packs().items():
        try:
            pack = factory()
        except Exception:
            continue
        meta = _pack_metadata(pack)
        regime = str(meta.get("jurisdiction") or "UNKNOWN")
        out.setdefault(regime, []).append({"pack": name, **meta})
    return out


@app.command("list")
def list_regimes(ctx: typer.Context, json_flag: bool = JSON_OPTION) -> None:
    """List jurisdictions known via installed rule packs."""
    json_output = json_flag or bool(ctx.obj and ctx.obj.get("settings") and ctx.obj["settings"].json_output)
    regimes = _all_regimes()
    payload = {
        "count": len(regimes),
        "regimes": {k: len(v) for k, v in regimes.items()},
    }
    if json_output:
        print_json(payload)
        return
    table = Table(title="regulog regimes list", show_header=True, header_style="bold")
    table.add_column("regime")
    table.add_column("packs")
    table.add_column("jurisdiction_type(s)")
    if not regimes:
        table.add_row("(none)", "0", "")
    for regime, packs in sorted(regimes.items()):
        types = set()
        for p in packs:
            jt = p.get("jurisdiction_types") or {}
            types.update(str(v) for v in jt.values() if v)
        table.add_row(regime, str(len(packs)), ", ".join(sorted(types)) or "—")
    print_rich(table)


@app.command("info")
def info(
    ctx: typer.Context,
    json_flag: bool = JSON_OPTION,
    regime: str = typer.Argument(..., help="Regime name, e.g. 'UK', 'EU'."),
) -> None:
    """Show packs and rule lists for a single regime."""
    json_output = json_flag or bool(ctx.obj and ctx.obj.get("settings") and ctx.obj["settings"].json_output)
    regimes = _all_regimes()
    if regime not in regimes:
        exit_with(
            EXIT_INVALID_INPUT,
            f"[red]error[/red]: regime {regime!r} not found. "
            f"Available: {sorted(regimes) or '(none)'}",
        )
    payload = {"regime": regime, "packs": regimes[regime]}
    if json_output:
        print_json(payload)
        return
    table = Table(title=f"regulog regimes info {regime}", show_header=True, header_style="bold")
    table.add_column("pack")
    table.add_column("name")
    table.add_column("version")
    table.add_column("regulations")
    table.add_column("jurisdiction_types")
    for entry in payload["packs"]:
        jt = entry.get("jurisdiction_types") or {}
        table.add_row(
            str(entry.get("pack", "")),
            str(entry.get("name", "")),
            str(entry.get("version", "")),
            str(entry.get("regulation_count", 0)),
            ", ".join(f"{k}={v}" for k, v in sorted(jt.items())) or "—",
        )
    print_rich(table)


__all__ = ["app"]
