"""Prometheus metrics: histograms + counters for the verification request path.

Counters / histograms are declared at module import time so they live in the
default :mod:`prometheus_client` registry — that's what ``/v1/metrics``
serialises. Three series matter:

* ``regulog_verify_requests_total{outcome=...}`` — verification call count,
  labelled by outcome (``compliant`` / ``noncompliant`` / ``error``).
* ``regulog_verify_duration_seconds`` — histogram of end-to-end ``/v1/verify``
  latency (request wall-clock, not just the kernel).
* ``regulog_proof_store_operations_total{op,outcome}`` — proof persistence
  observability.

The histograms use SLO-tuned buckets centred on the < 10 ms p50 target.
"""

from __future__ import annotations

import time
from typing import Awaitable, Callable

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


# Buckets in seconds — 0.5 ms up to 5 s.
_BUCKETS = (
    0.0005, 0.001, 0.002, 0.005, 0.010, 0.020, 0.050, 0.100,
    0.250, 0.500, 1.000, 2.500, 5.000,
)


VERIFY_REQUESTS = Counter(
    "regulog_verify_requests_total",
    "Total verification requests served, labelled by outcome.",
    ["outcome"],
)
VERIFY_DURATION = Histogram(
    "regulog_verify_duration_seconds",
    "End-to-end /v1/verify request latency.",
    buckets=_BUCKETS,
)
PROOF_STORE_OPS = Counter(
    "regulog_proof_store_operations_total",
    "Proof store operations, labelled by op (put|get|list|replay) and outcome.",
    ["op", "outcome"],
)
HTTP_REQUESTS = Counter(
    "regulog_http_requests_total",
    "All HTTP requests, labelled by method, path template, and status class.",
    ["method", "path", "status_class"],
)


def _status_class(code: int) -> str:
    return f"{code // 100}xx"


def _path_template(request: Request) -> str:
    """Use the matched route template if FastAPI matched one; fallback to URL path."""
    route = request.scope.get("route")
    if route is not None and getattr(route, "path", None):
        return route.path
    return request.url.path


class MetricsMiddleware(BaseHTTPMiddleware):
    """Records HTTP-level counters; verify-specific timing is in the route."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start = time.perf_counter()
        try:
            response = await call_next(request)
            status = response.status_code
        except Exception:
            HTTP_REQUESTS.labels(
                method=request.method,
                path=_path_template(request),
                status_class="5xx",
            ).inc()
            raise
        HTTP_REQUESTS.labels(
            method=request.method,
            path=_path_template(request),
            status_class=_status_class(status),
        ).inc()
        # The verify route also records to VERIFY_DURATION; this middleware
        # gives a safety-net request time too. Currently unused as a series
        # but kept here so future per-route histograms can plug in cleanly.
        _ = time.perf_counter() - start
        return response


def render_metrics(registry: CollectorRegistry | None = None) -> Response:
    """Return a Prometheus exposition response from the default registry."""
    payload = generate_latest(registry) if registry is not None else generate_latest()
    return Response(content=payload, media_type=CONTENT_TYPE_LATEST)


def register_metrics_routes(app) -> None:  # type: ignore[no-untyped-def]
    """Optional helper if a host wants to wire ``/v1/metrics`` outside the
    :mod:`regulog_server.routes.health` module — the default app uses the
    routes module, so this is here for embedders.
    """

    @app.get("/v1/metrics", include_in_schema=False)
    def metrics() -> Response:
        return render_metrics()


__all__ = [
    "VERIFY_REQUESTS",
    "VERIFY_DURATION",
    "PROOF_STORE_OPS",
    "HTTP_REQUESTS",
    "MetricsMiddleware",
    "render_metrics",
    "register_metrics_routes",
]
