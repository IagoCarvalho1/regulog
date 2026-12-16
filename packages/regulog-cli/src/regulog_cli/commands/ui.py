"""``regulog samples`` and ``regulog ui``."""

from __future__ import annotations

import ipaddress
import socket
import tempfile
import threading
import time
import webbrowser
from typing import Optional

import typer
from rich.table import Table

from regulog_cli.shared import (
    EXIT_INVALID_INPUT,
    JSON_OPTION,
    exit_with,
    print_json,
    print_rich,
    print_stderr,
    require,
)


def samples_cmd(
    ctx: typer.Context,
    pack_id: Optional[str] = typer.Argument(
        None, help="A pack id to show its rules and Datalog; omit to list packs and scenarios.",
    ),
    json_flag: bool = JSON_OPTION,
) -> None:
    """List the bundled sample packs and scenarios, or show one pack's rules."""
    from regulog_core import samples

    settings = ctx.obj.get("settings") if ctx.obj else None
    json_output = json_flag or bool(settings and settings.json_output)

    if pack_id:
        try:
            pack = samples.get_pack(pack_id)
        except KeyError as exc:
            exit_with(EXIT_INVALID_INPUT, f"[red]error[/red]: {exc.args[0]}")
        data = samples.pack_summary(pack, with_rules=True)
        if json_output:
            print_json(data)
            return
        table = Table(title=f"{pack.title} ({pack.id})", show_lines=True, title_justify="left")
        table.add_column("id", style="bold")
        table.add_column("rule (illustrative paraphrase)")
        table.add_column("Datalog")
        for reg in data["regulations"]:
            table.add_row(reg["id"], reg["text"], reg.get("datalog") or "(built-in verifier)")
        print_rich(table)
        print_rich(f"[dim]rule-pack sha256 {data['rule_pack_sha256']}\n{samples.DISCLAIMER}[/]")
        return

    data = {
        "disclaimer": samples.DISCLAIMER,
        "packs": [samples.pack_summary(p) for p in samples.list_packs()],
        "scenarios": [s.to_dict() for s in samples.list_scenarios()],
    }
    if json_output:
        print_json(data)
        return
    packs = Table(title="Sample packs", title_justify="left")
    packs.add_column("pack", style="bold")
    packs.add_column("rules")
    packs.add_column("engines")
    packs.add_column("what it covers")
    for p in data["packs"]:
        packs.add_row(p["id"], str(p["rules_count"]), " + ".join(p["engines"]), p["summary"])
    print_rich(packs)
    sc = Table(title="Scenarios (regulog verify --example ID)", title_justify="left")
    sc.add_column("id", style="bold")
    sc.add_column("pack")
    sc.add_column("verdict")
    sc.add_column("title")
    for s in data["scenarios"]:
        sc.add_row(s["id"], s["pack_id"], s["expect"], s["title"])
    print_rich(sc)
    print_rich(f"[dim]{samples.DISCLAIMER}[/]")


def _free_port(host: str) -> int:
    with socket.socket() as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def ui(
    host: str = typer.Option("127.0.0.1", "--host", help="Bind address (loopback by default)."),
    port: int = typer.Option(8765, "--port", help="Port; 0 picks a free one."),
    no_browser: bool = typer.Option(False, "--no-browser", help="Do not open a browser."),
    proof_dir: Optional[str] = typer.Option(
        None, "--proof-dir", help="Where proof records are stored (default: a new temp dir).",
    ),
) -> None:
    """Start the local web UI on 127.0.0.1 and open it in your browser."""
    require("regulog_server", install_hint="install regulog-cli[ui] or run "
            "`uv sync --all-packages`")
    import uvicorn

    from regulog_server.app import create_app
    from regulog_server.settings import ServerSettings

    if not _is_loopback(host):
        print_stderr(
            f"[yellow]warning[/yellow]: binding to {host}; the UI has no authentication, so "
            "anyone who can reach this address can use it."
        )
    if port == 0:
        port = _free_port(host)
    store = proof_dir or tempfile.mkdtemp(prefix="regulog-ui-proofs-")
    settings = ServerSettings(
        bind_host=host, bind_port=port, ui_enabled=True, persist_proofs=True,
        proof_store=f"fs://{store}", log_format="text", log_level="WARNING",
        allow_empty_pack_set=True,
    )
    url = f"http://{'127.0.0.1' if host in ('0.0.0.0', '::') else host}:{port}/ui/"
    print_rich(f"[bold]regulog ui[/] running at [bold #b79b52]{url}[/]  (Ctrl+C to stop)")
    print_rich(f"[dim]API docs: {url.replace('/ui/', '/docs')} · proof records: {store}[/]")
    if not no_browser:
        def _open() -> None:
            time.sleep(1.0)
            webbrowser.open(url)

        threading.Thread(target=_open, daemon=True).start()
    uvicorn.run(create_app(settings), host=host, port=port, log_level="warning")


__all__ = ["samples_cmd", "ui"]
