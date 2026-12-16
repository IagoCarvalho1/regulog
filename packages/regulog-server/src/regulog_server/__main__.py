"""``regulog-server`` console script — uvicorn-based entrypoint.

Usage::

    regulog-server [--host HOST] [--port PORT] [--workers N] [--reload] ...

Most flags pass through to uvicorn unchanged. The ones that don't (host /
port) override the same-named values from :class:`ServerSettings`. Every
other server knob (proof store URL, auth mode, etc.) is configured via the
``REGULOG_SERVER_*`` environment variables.

This module also supports ``python -m regulog_server`` for symmetry with the
sibling CLI package.
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from regulog_server.settings import ServerSettings


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="regulog-server",
        description=(
            "Run the regulog FastAPI verification service. Configuration is "
            "loaded from REGULOG_SERVER_* environment variables; flags below "
            "override the network-binding subset."
        ),
    )
    p.add_argument("--host", default=None, help="Bind host (default from settings).")
    p.add_argument(
        "--port",
        type=int,
        default=None,
        help="Bind port (default from settings; pass 0 to let the OS pick).",
    )
    p.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of uvicorn worker processes (default: 1).",
    )
    p.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload (development only).",
    )
    p.add_argument(
        "--log-level",
        default=None,
        help="Logging level passed to uvicorn (overrides settings).",
    )
    p.add_argument(
        "--app",
        default="regulog_server.app:create_app",
        help=(
            "Importable path to the FastAPI app or factory. Defaults to "
            "regulog_server.app:create_app (factory). Override to plug in a "
            "preconfigured app instance."
        ),
    )
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    # Defer importing uvicorn until we actually run it — keeps `--help` cheap.
    import uvicorn  # noqa: WPS433 — late import is intentional

    settings = ServerSettings()
    host = args.host or settings.bind_host
    port = settings.bind_port if args.port is None else args.port
    log_level = (args.log_level or settings.log_level).lower()

    uvicorn.run(
        args.app,
        host=host,
        port=port,
        workers=args.workers,
        reload=args.reload,
        log_level=log_level,
        factory=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
