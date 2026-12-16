"""``regulog quality`` — score a regulog rule set against quality metrics.

Capability-gated on ``regulog-pipeline``: the quality evaluator agent lives
there. The command reads the rule set as JSON, hands it to the agent,
and prints either a Rich table or a JSON record of the metrics.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict

import typer
from rich.table import Table

from regulog_cli.shared import (
    EXIT_INVALID_INPUT,
    exit_with,
    print_json,
    print_rich,
    require,
)


def quality(
    ctx: typer.Context,
    rule_set_path: Path = typer.Argument(..., exists=True, readable=True),
    json_flag: bool = typer.Option(False, "--json", help="Emit JSON instead of a table."),
    verbose: bool = typer.Option(False, "--verbose", help="Show detailed metrics."),
) -> None:
    """Run the quality evaluator on the rule set."""
    settings = ctx.obj.get("settings") if ctx.obj else None
    json_output = json_flag or bool(settings and settings.json_output)

    try:
        data = json.loads(rule_set_path.read_text())
    except (json.JSONDecodeError, OSError) as exc:
        exit_with(EXIT_INVALID_INPUT, f"[red]error[/red]: cannot read rule set: {exc}")

    rules = data.get("rules") if isinstance(data, dict) else data
    if not isinstance(rules, list):
        exit_with(
            EXIT_INVALID_INPUT,
            "[red]error[/red]: rule set must contain a 'rules' list",
        )

    pipeline = require("regulog_pipeline")
    QualityEvaluatorAgent = pipeline.agents.quality_evaluator.QualityEvaluatorAgent

    agent = QualityEvaluatorAgent("quality_evaluator")

    async def _run() -> Dict[str, Any]:
        return await agent.evaluate_rule_set(
            rules=rules,
            document_metadata=data.get("source_documents", []) if isinstance(data, dict) else [],
        )

    metrics = asyncio.run(_run())

    if json_output:
        print_json(metrics)
        return

    table = Table(title="regulog quality", show_header=True, header_style="bold")
    table.add_column("metric")
    table.add_column("value")
    table.add_row("rule_set", str(rule_set_path))
    table.add_row("rules", str(len(rules)))
    table.add_row("quality_score", f"{metrics.get('quality_score', 0.0):.3f}")
    if verbose:
        for key, value in metrics.items():
            if key == "quality_score":
                continue
            table.add_row(str(key), str(value))
    print_rich(table)


__all__ = ["quality"]
