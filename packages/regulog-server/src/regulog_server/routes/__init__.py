"""HTTP route modules for the regulog server.

Each sub-module owns a slice of the v1 API. :func:`register_routes` is the
single registration point invoked by the FastAPI app factory.
"""

from __future__ import annotations

from fastapi import FastAPI

from regulog_server.routes import health, proofs, regimes, rule_packs, samples, verify


def register_routes(app: FastAPI) -> None:
    """Attach every v1 router to the application."""
    app.include_router(verify.router, prefix="/v1")
    app.include_router(proofs.router, prefix="/v1")
    app.include_router(rule_packs.router, prefix="/v1")
    app.include_router(regimes.router, prefix="/v1")
    app.include_router(health.router, prefix="/v1")
    settings = getattr(app.state, "settings", None)
    if settings is not None and settings.ui_enabled:
        app.include_router(samples.router, prefix="/v1")
        from regulog_server.ui import mount_ui

        mount_ui(app)


__all__ = ["register_routes"]
