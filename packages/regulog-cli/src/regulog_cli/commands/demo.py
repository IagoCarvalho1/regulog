"""``regulog demo``: an offline tour of what regulog does, from real runs.

1. a cryptoasset promotion is blocked, with the cited rules, the Datalog
   derivation, the audit trail and two engines agreeing;
2. a compliant promotion is released;
3. the verdict is a proof record that replays to the same result;
4. a LangGraph agent's tool call is blocked by regulog's LangGraph adapter;
5. retrieval misses the relevant rule and the request escalates (fail closed);
6. two engines disagree and the request is refused.

No API keys and no network. Steps 4 and 5 need the workspace extras
(``uv sync --all-packages --all-extras``); without them they are skipped with
an install hint. Exits 0 when the tour ran.
"""

from __future__ import annotations

import io
import json
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from regulog_cli.shared import JSON_OPTION, print_json

DEMO_SCHEMA = "regulog.demo/v1"

_STYLE = {"released": "bold green", "blocked": "bold red", "escalated": "bold yellow",
          "refused": "bold magenta"}


def _verdict(v: str) -> str:
    return f"[{_STYLE.get(v, 'bold')}]{v.upper()}[/]"


def _rule_text(pack_id: str, reg_id: str) -> str:
    from regulog_core.samples import get_pack

    try:
        return get_pack(pack_id).regulation(reg_id)["text"]
    except KeyError:
        return ""


def _show_verdict(console: Console, pack_id: str, result: Dict[str, Any],
                  *, full: bool = True) -> None:
    console.print(f"Verdict: {_verdict(result['verdict'])}")
    if result["regulations_cited"]:
        table = Table(show_lines=True, title_justify="left")
        table.add_column("Rule that fired", style="bold")
        table.add_column("Rule text (illustrative paraphrase)")
        for rid in result["regulations_cited"]:
            table.add_row(rid, _rule_text(pack_id, rid))
        console.print(table)
    if full and result["derivation_steps"]:
        tree = Tree("[bold]Datalog derivation[/]")
        for step in result["derivation_steps"]:
            node = tree.add(f"[magenta]{step['derived']}[/]  <- "
                            f"{', '.join(step.get('regulation_ids') or []) or '?'}")
            for premise in step.get("premises") or []:
                node.add(f"[dim]{premise}[/]")
        console.print(tree)
    if full and result["audit_trail"]:
        console.print("[bold]Audit trail[/] (an independently written checklist)")
        for line in result["audit_trail"]:
            console.print(f"  - {line}")
    for reason in result.get("escalation_reasons") or []:
        console.print(f"[yellow]Escalation:[/] {reason}")
    consistent = result.get("engines_consistent")
    engines = " + ".join(result.get("engines_run") or [])
    agree = ("n/a (one engine)" if consistent is None
             else "[green]yes[/]" if consistent else "[bold red]NO[/]")
    console.print(f"[bold]Engines:[/] {engines}; agree: {agree}")


def _show_carveout(out: Console, run: Dict[str, Any]) -> None:
    block = run["result"]["carveout"]
    facts = block.get("facts", {}).get("counts", {})
    out.print(f"[dim]{run['one_liner']}[/]")
    out.print(Panel(run["text"], title=f"[bold]carveout:{run['pack']}[/] · tool call "
                    f"send_promotion · client: retail", border_style="#14324f", expand=False))
    out.print(f"Facts: {facts.get('supplied', 0)} supplied by the deployment, "
              f"{facts.get('extracted', 0)} extracted from the text, "
              f"{facts.get('unknown', 0)} unknown")
    out.print(f"Verdict: {_verdict(run['result']['verdict'])}  "
              f"tool ran: {'yes' if run['tool_call']['ran'] else 'no'}")
    quoted = run["quoted"]
    if quoted:
        out.print(Panel("\n".join(f"[bold]{escape(p['provision_id'])}[/]  {escape(p['text'])}"
                                  for p in quoted),
                        title=("verbatim statute text, sha256 "
                               + ("checked" if all(p["sha256_verified"] for p in quoted)
                                  else "NOT verified") + f" ({quoted[0]['licence']})"),
                        border_style="#b79b52", expand=False))
    out.print(f"decision_id {run['decision_id']}")
    dm = run["default_mode"]
    out.print(f"[dim]With carveout's default require_approved the same call is "
              f"{dm['verdict']}: every rule in the pack is still draft.[/]")
    out.print(f"[dim]{run['caveat']}[/]")


def _header(console: Console, n: int, title: str) -> None:
    console.rule(f"[bold]{n}. {title}[/]", align="left", style="#b79b52")


def run_demo(proof_dir: Path, console: Optional[Console] = None) -> Dict[str, Any]:
    """Run every step; print to ``console`` if given. Returns the JSON report."""
    from regulog_core import samples, write_proof
    from regulog_core.samples import tour

    out = console or Console(file=io.StringIO())
    steps: List[Dict[str, Any]] = []

    def scenario_step(n: int, scenario_id: str, *, full: bool = True) -> Dict[str, Any]:
        sc = samples.get_scenario(scenario_id)
        _header(out, n, sc.title)
        run = tour.run_scenario(scenario_id)
        client = ", ".join(f"{k}={v}" for k, v in sc.client_profile.items())
        out.print(Panel(sc.text, title=f"[bold]{sc.pack_id}[/] · client: {client}",
                        border_style="#14324f", expand=False))
        if run["retrieval"]:
            r = run["retrieval"]
            out.print(f"Retrieval (top {r['top_k']} of {len(r['retrieved']) + len(r['not_retrieved'])}): "
                      f"{', '.join(h['id'] for h in r['retrieved'])}")
            out.print(f"[dim]not retrieved: {', '.join(r['not_retrieved'])}[/]")
        _show_verdict(out, sc.pack_id, run["result"], full=full)
        path = write_proof(run["record"], proof_dir)
        out.print(f"[dim]{sc.explain}[/]")
        out.print(f"[dim]proof record {run['record']['proof_id']} -> {path}[/]\n")
        step = {"id": scenario_id, "title": sc.title, "pack_id": sc.pack_id,
                "text": sc.text, "client_profile": sc.client_profile,
                "retrieval": run["retrieval"], "result": run["result"],
                "proof_path": str(path)}
        steps.append(step)
        return step

    blocked = scenario_step(1, "promotion-blocked")
    scenario_step(2, "promotion-released", full=False)

    _header(out, 3, "Every verdict is a proof record you can replay")
    record = samples.replay(json.loads(Path(blocked["proof_path"]).read_text()))
    out.print(f"Replaying {record['proof_id']} from its stored inputs:")
    out.print(f"  rule-pack sha256 {record['rule_pack_sha256'][:16]}... matches: "
              f"{'yes' if record['digests_match'] else 'NO'}")
    out.print(f"  verdict {record['stored']['verdict']} -> {record['recomputed']['verdict']}: "
              f"{'[green]reproduced[/]' if record['reproduced'] else '[red]NOT reproduced[/]'}")
    out.print(f"[dim]same as: regulog replay {blocked['proof_path']}[/]\n")
    steps.append({"id": "replay", "title": "Proof replay", "replay": {
        k: record[k] for k in ("proof_id", "reproduced", "digests_match", "verdict_matches",
                               "differences", "rule_pack_sha256")}})

    _header(out, 4, "An agent's tool call is blocked (LangGraph adapter)")
    try:
        run = tour.adapter_run()
        out.print(f"[dim]graph: {run['graph']}; {run['agent']}; checked with "
                  f"{run['adapter']}[/]")
        for r in run["runs"]:
            out.print(f"  {r['request_id']} {r['request']!r}")
            out.print(f"    tool call {r['tool_call']['tool']} -> {_verdict(r['verdict'])} "
                      f"{', '.join(r['regulations_cited'])}  path: {' -> '.join(r['path'])}")
        out.print(f"  tools executed: {run['executed']}\n")
        steps.append({"id": "adapter", "title": "LangGraph tool call gated", "adapter": run})
    except tour.MissingCapability as exc:
        out.print(f"[yellow]skipped:[/] {exc}\n")
        steps.append({"id": "adapter", "skipped": str(exc)})

    _header(out, 5, "The same tool call checked against statute text (backed by carveout)")
    try:
        run = tour.carveout_run()
        _show_carveout(out, run)
        path = write_proof(run["record"], proof_dir)
        out.print(f"[dim]proof record -> {path}; regulog replay reproduces decision_id[/]\n")
        steps.append({"id": "carveout", "title": "Backed by carveout",
                      "pack_id": run["pack"], "text": run["text"],
                      "client_profile": run["client_profile"], "result": run["result"],
                      "decision_id": run["decision_id"], "default_mode": run["default_mode"],
                      "tool_call": run["tool_call"], "replay": run["replay"],
                      "proof_path": str(path)})
    except tour.MissingCapability as exc:
        out.print(f"[yellow]skipped:[/] {exc}\n")
        steps.append({"id": "carveout", "skipped": str(exc)})

    try:
        scenario_step(6, "retrieval-miss", full=False)
    except tour.MissingCapability as exc:
        _header(out, 6, "Retrieval misses the rule")
        out.print(f"[yellow]skipped:[/] {exc}\n")
        steps.append({"id": "retrieval-miss", "skipped": str(exc)})

    scenario_step(7, "engines-disagree", full=True)

    out.rule(style="#b79b52")
    out.print("[bold]Try next[/]")
    for cmd, what in [
        ("regulog ui", "the same tour in your browser, plus ingestion and rule browsing"),
        ("regulog verify --sample suitability --scenario 'Buy £20k of Bitcoin' "
         "--client '{\"knowledge_score\": 2, \"liquid_assets\": 30000}'", "your own request"),
        ("regulog samples crypto-promotions", "the rules and their Datalog"),
        ("regulog guide", "commands, verdict JSON and exit codes (for coding agents)"),
    ]:
        out.print(f"  [bold #b79b52]$[/] {cmd}\n    [dim]{what}[/]")
    out.print(f"\n[dim]{samples.DISCLAIMER}[/]")
    return {"schema": DEMO_SCHEMA, "disclaimer": samples.DISCLAIMER,
            "proof_dir": str(proof_dir), "steps": steps}


def demo(
    ctx: typer.Context,
    json_flag: bool = JSON_OPTION,
    proof_dir: Optional[Path] = typer.Option(
        None, "--proof-dir", help="Where to write proof records (default: a new temp dir).",
    ),
) -> None:
    """Offline tour, no API keys: block, release, replay, a gated agent, fail closed."""
    settings = ctx.obj.get("settings") if ctx.obj else None
    json_output = json_flag or bool(settings and settings.json_output)
    target = proof_dir or Path(tempfile.mkdtemp(prefix="regulog-demo-"))
    if json_output:
        print_json(run_demo(target))
        return
    console = Console()
    console.print(Panel(
        "regulog checks an AI agent's proposed action against Datalog rules before it "
        "happens.\nEverything below is a real run on bundled sample rules: offline, no API keys.",
        title="[bold]regulog demo[/]", border_style="#b79b52", expand=False))
    run_demo(target, console)


__all__ = ["demo", "run_demo", "DEMO_SCHEMA"]
