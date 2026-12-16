"""Serve the local web UI (built from ``ui/`` at the repository root).

The Vue + Tailwind sources live in ``ui/``; ``npm run build`` writes the
compiled assets into ``static/`` here, and they are committed so Python users
never need Node. Only files inside ``static/`` are served.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

STATIC_DIR = Path(__file__).resolve().parent / "static"

_MISSING = """<!doctype html><meta charset="utf-8"><title>regulog</title>
<p>The regulog web UI has not been built. Run <code>cd ui &amp;&amp; npm ci &amp;&amp;
npm run build</code> in a source checkout. The JSON API is at <a href="/docs">/docs</a>.</p>"""


def mount_ui(app: FastAPI) -> None:
    """Serve the UI at ``/ui/`` and redirect ``/`` to it."""

    @app.get("/", include_in_schema=False)
    async def _root() -> RedirectResponse:
        return RedirectResponse("/ui/")

    if (STATIC_DIR / "index.html").is_file():
        app.mount("/ui", StaticFiles(directory=STATIC_DIR, html=True), name="ui")
    else:
        @app.get("/ui/", include_in_schema=False)
        async def _missing() -> HTMLResponse:
            return HTMLResponse(_MISSING, status_code=503)


__all__ = ["STATIC_DIR", "mount_ui"]
