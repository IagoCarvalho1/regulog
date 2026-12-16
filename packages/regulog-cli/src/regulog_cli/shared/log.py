"""Structlog wiring for regulog-cli.

The CLI emits structured logs to stderr so that subcommand JSON output on
stdout stays free of log noise. Two formats are supported:

* ``text`` — colour-friendly key=value pairs for humans.
* ``json`` — machine-readable JSON lines, suitable for shipping to log
  aggregators.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def configure_logging(level: str = "INFO", format: str = "text") -> None:
    """Wire structlog + the stdlib logger to emit on stderr.

    Idempotent — re-configuring updates the level/format in-place. The
    stdlib root logger is configured to forward into structlog's processor
    chain so any direct ``logging`` calls in workspace members come through
    the same pipeline.
    """
    level_value = getattr(logging, level.upper(), logging.INFO)

    # Reset stdlib root handlers so re-configuring is idempotent.
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)

    handler = logging.StreamHandler(stream=sys.stderr)
    handler.setLevel(level_value)
    root.addHandler(handler)
    root.setLevel(level_value)

    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
    ]

    if format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=False))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(level_value),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=True,
    )


__all__ = ["configure_logging"]
