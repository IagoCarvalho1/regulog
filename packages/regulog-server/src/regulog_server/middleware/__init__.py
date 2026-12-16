"""HTTP middleware: auth, tracing, metrics."""

from __future__ import annotations

from regulog_server.middleware.auth import AuthMiddleware
from regulog_server.middleware.metrics import MetricsMiddleware, register_metrics_routes
from regulog_server.middleware.tracing import install_tracing


def install_middleware(app, settings) -> None:  # type: ignore[no-untyped-def]
    """Wire every middleware in dependency order."""
    from fastapi.middleware.cors import CORSMiddleware

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.add_middleware(MetricsMiddleware)
    app.add_middleware(AuthMiddleware, settings=settings)
    install_tracing(app)


__all__ = [
    "AuthMiddleware",
    "MetricsMiddleware",
    "install_middleware",
    "install_tracing",
    "register_metrics_routes",
]
