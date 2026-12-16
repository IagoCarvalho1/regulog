"""OpenTelemetry tracing — graceful no-op when extras are not installed.

The ``[tracing]`` extras pull in ``opentelemetry-api``, ``-sdk``, and the
FastAPI instrumentor. When those packages are missing :func:`install_tracing`
silently does nothing so a deployer who doesn't want tracing can ship without
the extras.

Configuration (exporter, sampler, resource) is the responsibility of the
runtime environment — typically via ``OTEL_*`` env vars handled by the SDK
itself.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def install_tracing(app) -> None:  # type: ignore[no-untyped-def]
    """Wire OpenTelemetry FastAPI instrumentation when available."""
    try:
        from opentelemetry.instrumentation.fastapi import (  # type: ignore[import-not-found]
            FastAPIInstrumentor,
        )
    except ImportError:
        logger.debug(
            "opentelemetry-instrumentation-fastapi not installed; "
            "tracing disabled. Install regulog-server[tracing] to enable.",
        )
        return

    try:
        FastAPIInstrumentor.instrument_app(app)
    except Exception as exc:  # pragma: no cover - defensive only
        logger.warning("OpenTelemetry instrumentation failed: %s", exc)


__all__ = ["install_tracing"]
