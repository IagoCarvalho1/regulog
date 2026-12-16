"""``regulog index`` — build a zvec semantic index from a regulation corpus.

Capability-gated on ``regulog-search``.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, List

import typer

from regulog_cli.shared import (
    EXIT_INVALID_INPUT,
    exit_with,
    print_json,
    print_rich,
    require,
)


def index(
    ctx: typer.Context,
    input_path: Path = typer.Option(..., "--input", exists=True, readable=True),
    output_path: Path = typer.Option(..., "--output"),
    backend: str = typer.Option("zvec", "--backend"),
    json_flag: bool = typer.Option(False, "--json"),
) -> None:
    """Read a JSON list of regulations, build a zvec index, persist it."""
    settings = ctx.obj.get("settings") if ctx.obj else None
    json_output = json_flag or bool(settings and settings.json_output)

    if backend != "zvec":
        exit_with(EXIT_INVALID_INPUT, f"[red]error[/red]: unsupported backend {backend!r}")

    try:
        data: Any = json.loads(input_path.read_text())
    except (json.JSONDecodeError, OSError) as exc:
        exit_with(EXIT_INVALID_INPUT, f"[red]error[/red]: cannot read input: {exc}")

    regulations: List[Any]
    if isinstance(data, list):
        regulations = data
    elif isinstance(data, dict) and "regulations" in data:
        regulations = list(data["regulations"])
    else:
        exit_with(
            EXIT_INVALID_INPUT,
            "[red]error[/red]: input must be a JSON list or {'regulations': [...]}",
        )

    search = require("regulog_search")
    ZVectorRuleIndex = search.zvector_engine.ZVectorRuleIndex

    output_path.mkdir(parents=True, exist_ok=True)
    idx = ZVectorRuleIndex(path=str(output_path))

    async def _run() -> None:
        await idx.index_regulations(regulations)

    asyncio.run(_run())

    payload = {
        "indexed": len(regulations),
        "output": str(output_path),
        "backend": backend,
    }
    if json_output:
        print_json(payload)
    else:
        from rich.table import Table

        table = Table(title="regulog index", show_header=True, header_style="bold")
        table.add_column("field")
        table.add_column("value")
        for k, v in payload.items():
            table.add_row(str(k), str(v))
        print_rich(table)


__all__ = ["index"]
