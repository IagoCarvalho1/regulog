"""Authentication middleware.

Three modes:

* ``none`` — every request is admitted. The default for development.
* ``bearer`` — the request must carry ``Authorization: Bearer <token>`` whose
  token equals ``settings.auth_token``. ``settings.auth_token`` must be set
  or the server refuses to start.
* ``mtls`` — terminates at the reverse proxy. The middleware looks for the
  forwarded ``X-Client-Cert`` header (or any other header populated by your
  proxy) and admits the request when it is present and non-empty. Validation
  of the certificate itself is the proxy's responsibility — we only enforce
  presence here.

Health and metrics endpoints (``/v1/healthz``, ``/v1/readyz``,
``/v1/metrics``) are always accessible regardless of mode so liveness probes
keep working.
"""

from __future__ import annotations

from typing import Iterable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from regulog_server.settings import ServerSettings


_PUBLIC_PATHS: frozenset[str] = frozenset({
    "/v1/healthz",
    "/v1/readyz",
    "/v1/metrics",
    "/openapi.json",
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
})


def _is_public(path: str, public: Iterable[str] = _PUBLIC_PATHS) -> bool:
    if path in public:
        return True
    # FastAPI mounts /docs assets under /docs/...
    return path.startswith("/docs/") or path.startswith("/redoc/")


class AuthMiddleware(BaseHTTPMiddleware):
    """Bearer-token + mTLS hook gating per :class:`ServerSettings.auth_mode`."""

    def __init__(self, app, settings: ServerSettings) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.settings = settings

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        mode = (self.settings.auth_mode or "none").lower()
        if mode == "none" or _is_public(request.url.path):
            return await call_next(request)

        if mode == "bearer":
            expected = self.settings.auth_token
            if not expected:
                return JSONResponse(
                    {"detail": "server misconfigured: bearer auth requires auth_token"},
                    status_code=500,
                )
            header = request.headers.get("authorization", "")
            if not header.lower().startswith("bearer "):
                return JSONResponse(
                    {"detail": "missing bearer token"}, status_code=401,
                )
            token = header.split(" ", 1)[1].strip()
            if token != expected:
                return JSONResponse(
                    {"detail": "invalid bearer token"}, status_code=401,
                )
            return await call_next(request)

        if mode == "mtls":
            cert = request.headers.get("x-client-cert", "").strip()
            if not cert:
                return JSONResponse(
                    {"detail": "missing X-Client-Cert from reverse proxy"},
                    status_code=401,
                )
            return await call_next(request)

        return JSONResponse(
            {"detail": f"unknown auth_mode {mode!r}"}, status_code=500,
        )


__all__ = ["AuthMiddleware"]
