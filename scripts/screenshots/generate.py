"""Regenerate the README screenshots from real runs.

Every image is produced by actually running the command shown in its title
bar; nothing is mocked. Terminal output is captured with colours, converted to
HTML with Rich, wrapped in a terminal-window frame and rendered to PNG with
headless Chromium. The API docs screenshot is taken from a locally started
``regulog-server``, and the web UI screenshots from ``regulog ui`` (each page is
opened through a deep link that runs the step on load). Images over 300 KB are
quantised with Pillow to stay small.

Usage (from the repository root, after ``uv sync --all-packages --all-extras``):

    uv run python scripts/screenshots/generate.py

Requirements: Chromium (``CHROMIUM`` env var, default ``/snap/bin/chromium``).
The snap build can only read files under $HOME, so intermediate HTML is
written to ``.screenshots-build/`` inside the repository (git-ignored).
"""

from __future__ import annotations

import html
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from rich.console import Console
from rich.terminal_theme import MONOKAI
from rich.text import Text

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "documentation" / "docs" / "assets" / "screenshots"
BUILD = ROOT / ".screenshots-build"
CHROMIUM = os.environ.get("CHROMIUM", "/snap/bin/chromium")
WIDTH_COLS = 100

FRAME = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body {{ margin: 0; background: #fbfaf7; }}
  .win {{ margin: 24px; border-radius: 10px; overflow: hidden;
          box-shadow: 0 8px 28px rgba(20, 50, 79, .28); background: #1e1f1c; }}
  .bar {{ background: #14324f; padding: 9px 14px; display: flex; align-items: center; gap: 8px; }}
  .dot {{ width: 12px; height: 12px; border-radius: 50%; display: inline-block; }}
  .title {{ color: #fbfaf7; font: 13px -apple-system, "Segoe UI", sans-serif;
            margin-left: 10px; opacity: .9; }}
  pre {{ margin: 0; padding: 14px 18px 18px; color: #f8f8f2;
         font: 14px/1.38 "DejaVu Sans Mono", "Menlo", monospace; white-space: pre; }}
  .prompt {{ color: #b79b52; }}
</style></head><body><div class="win">
<div class="bar"><span class="dot" style="background:#ff5f56"></span>
<span class="dot" style="background:#ffbd2e"></span><span class="dot" style="background:#27c93f"></span>
<span class="title">{title}</span></div>
<pre><span class="prompt">$</span> {command}
{body}</pre></div></body></html>
"""


def run_captured(cmd: list[str], env_extra: dict | None = None) -> str:
    env = dict(os.environ, FORCE_COLOR="1", COLUMNS=str(WIDTH_COLS), TERM="xterm-256color",
               PYTHONWARNINGS="ignore", TQDM_DISABLE="1")
    env.update(env_extra or {})
    proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    return proc.stdout


def ansi_to_html_body(ansi: str) -> str:
    console = Console(record=True, width=WIDTH_COLS, file=io.StringIO(), force_terminal=True,
                      color_system="truecolor")
    console.print(Text.from_ansi(ansi.rstrip("\n")), end="")
    return console.export_html(inline_styles=True, theme=MONOKAI, code_format="{code}")


def render(html_text: str, name: str, height: int, width: int = 1000) -> Path:
    BUILD.mkdir(exist_ok=True)
    src = BUILD / f"{name}.html"
    src.write_text(html_text, encoding="utf-8")
    out = OUT / f"{name}.png"
    subprocess.run(
        [CHROMIUM, "--headless", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=1", f"--window-size={width},{height}",
         f"--screenshot={out}", src.as_uri()],
        check=True, capture_output=True,
    )
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    return out


def terminal_shot(name: str, title: str, command: str, ansi: str) -> Path:
    body = ansi_to_html_body(ansi)
    lines = ansi.rstrip("\n").count("\n") + 2
    height = 24 * 2 + 36 + 32 + int(lines * 19.4) + 8
    page = FRAME.format(title=html.escape(title), command=html.escape(command), body=body)
    out = render(page, name, height)
    shrink(out)
    return out


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def server_shots() -> None:
    port = free_port()
    regs = json.loads((ROOT / "examples" / "data" / "fca_sample_regulations.json").read_text())
    proc = subprocess.Popen(
        ["uv", "run", "regulog-server", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env=dict(os.environ, REGULOG_SERVER_ALLOW_EMPTY_PACK_SET="true",
                 REGULOG_SERVER_PERSIST_PROOFS="false"),
    )
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(120):
            try:
                urllib.request.urlopen(f"{base}/v1/healthz", timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("regulog-server did not start")

        body = {
            "scenario": "Recommend that my retail client puts £50,000 into Bitcoin",
            "client_profile": {"knowledge_score": 2, "is_retail": True, "risk_tolerance": "low"},
            "rules": [r for r in regs if r["id"] in ("COBS_22_2_1R", "COBS_10_2_1R")],
        }
        req = urllib.request.Request(f"{base}/v1/verify", data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json"})
        resp = json.loads(urllib.request.urlopen(req, timeout=30).read())
        pretty = json.dumps(resp, indent=2, ensure_ascii=False)
        console = Console(record=True, width=WIDTH_COLS, file=io.StringIO(), force_terminal=True)
        from rich.syntax import Syntax

        console.print(Syntax(pretty, "json", theme="monokai", background_color="#1e1f1c",
                             word_wrap=True))
        ansi = console.export_text(styles=True)
        command = (f"# POST {base}/v1/verify  body: retail Bitcoin scenario, "
                   "client profile, 2 sample FCA rules")
        terminal_shot("server-verify", "regulog-server: POST /v1/verify", command, ansi)

        render_url(f"{base}/docs", "server-openapi", height=1050)
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def render_url(url: str, name: str, height: int, width: int = 1200) -> Path:
    out = OUT / f"{name}.png"
    subprocess.run(
        [CHROMIUM, "--headless", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=1", "--virtual-time-budget=8000",
         f"--window-size={width},{height}", f"--screenshot={out}", url],
        check=True, capture_output=True,
    )
    shrink(out)
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    return out


MAX_BYTES = 290_000  # keep every image comfortably under 300 KB


def shrink(path: Path) -> None:
    """Quantise a PNG to a 256-colour palette if it is over MAX_BYTES."""
    if path.stat().st_size <= MAX_BYTES:
        return
    from PIL import Image

    with Image.open(path) as im:
        im.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT).save(
            path, optimize=True)


# (name, deep link, window height) for the web UI. Verify pages run first so
# the proofs page has records to open and replay.
UI_PAGES = [
    ("ui-verify-blocked", "#verify?scenario=promotion-blocked", 1180),
    ("ui-verify-suitability", "#verify?scenario=suitability-failure", 1180),
    ("ui-verify-escalated", "#verify?scenario=retrieval-miss", 1300),
    ("ui-verify-refused", "#verify?scenario=engines-disagree", 1180),
    ("ui-proofs", "#proofs?open=latest&replay=1", 900),
    # Needs regulog[carveout]; after ui-proofs so that page keeps showing a sample record.
    ("ui-verify-carveout", "#verify?scenario=carveout-hero", 1900),
    ("ui-rules", "#rules?query=Put%20%C2%A350%2C000%20of%20my%20savings%20into%20Bitcoin", 1000),
    ("ui-ingest", "#ingest?run=1", 1000),
    ("ui-adapters", "#adapters?run=1", 700),
]


def ui_shots() -> None:
    port = free_port()
    proofs = BUILD / "ui-proofs"
    proofs.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        ["uv", "run", "regulog", "ui", "--no-browser", "--port", str(port),
         "--proof-dir", str(proofs)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(120):
            try:
                urllib.request.urlopen(f"{base}/v1/samples", timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("regulog ui did not start")
        for name, link, height in UI_PAGES:
            render_url(f"{base}/ui/{link}", name, height=height, width=1280)
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def main() -> int:
    if not shutil.which(CHROMIUM) and not Path(CHROMIUM).exists():
        print(f"Chromium not found at {CHROMIUM}", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)

    cmd = "uv run python examples/finance/promotion_gate.py"
    terminal_shot("promotion-gate", "AI adviser promotion gate (examples/finance/promotion_gate.py)",
                  cmd, run_captured(cmd.split()))

    cmd = "uv run python examples/finance/langgraph_adviser.py"
    terminal_shot("langgraph-adviser", "LangGraph adviser workflow (examples/finance/langgraph_adviser.py)",
                  cmd, run_captured(cmd.split()))

    cmd = "uv run python examples/finance/carveout_langgraph_promotion.py"
    terminal_shot("carveout-langgraph",
                  "LangGraph adviser gated by a carveout pack "
                  "(examples/finance/carveout_langgraph_promotion.py)",
                  cmd, run_captured(cmd.split()))

    cmd = "uv run regulog demo"
    terminal_shot("regulog-demo", "regulog demo (offline, no API keys)", cmd,
                  run_captured(cmd.split()))

    server_shots()
    ui_shots()
    shutil.rmtree(BUILD, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
