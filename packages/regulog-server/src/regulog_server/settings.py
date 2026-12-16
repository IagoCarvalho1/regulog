"""Runtime configuration for ``regulog-server``.

All settings are namespaced ``REGULOG_SERVER_*`` to keep the server's environment
contract distinct from sibling packages (``regulog-cli`` uses ``REGULOG_*``). The
model validates eagerly at boot; an invalid env value fails the process before
the FastAPI app accepts traffic.

The defaults are deliberately conservative:

* ``proof_store`` points to ``/tmp`` — fine for local development, **not** for
  production. Set ``REGULOG_SERVER_PROOF_STORE=s3://...`` or ``postgres://...``
  in any environment that retains data across restarts.
* ``auth_mode=none`` — the server trusts every caller. In production the
  expectation is either bearer-token auth (``auth_mode=bearer``) or terminating
  mTLS at the reverse proxy and forwarding ``X-Client-Cert``
  (``auth_mode=mtls``). In mtls mode the header is only trusted from the
  addresses in ``mtls_trusted_proxies``; optionally also require a shared
  proxy secret and pin certificate fingerprints.
* ``batch_concurrency=16`` — bounds fan-out in ``/v1/verify:batch`` to avoid
  unbounded thread / event-loop pressure.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ServerSettings(BaseSettings):
    """Process-level configuration loaded from environment + ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="REGULOG_SERVER_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- bind / network --------------------------------------------------
    bind_host: str = "0.0.0.0"
    bind_port: int = 8080

    # --- logging ---------------------------------------------------------
    log_level: str = "INFO"
    log_format: str = "json"  # "json" | "text"

    # --- proof persistence ----------------------------------------------
    proof_store: str = "fs:///tmp/regulog/proofs"  # fs:// | s3:// | postgres://
    persist_proofs: bool = True

    # --- request handling ------------------------------------------------
    batch_concurrency: int = 16

    # --- auth ------------------------------------------------------------
    auth_mode: str = "none"  # none | bearer | mtls
    auth_token: Optional[str] = None
    # mtls mode trusts X-Client-Cert only from these proxy addresses (IPs or
    # CIDR ranges). Required when auth_mode=mtls: without it any client that
    # reaches the port could set the header itself (issue #6).
    mtls_trusted_proxies: List[str] = Field(default_factory=list)
    # Optional: a shared secret the proxy sends in X-Regulog-Proxy-Secret.
    mtls_proxy_secret: Optional[str] = None
    # Optional: SHA-256 fingerprints (hex, colons allowed) of the client
    # certificates to admit. The forwarded certificate must be PEM
    # (URL-encoded is fine, as nginx's $ssl_client_escaped_cert sends it).
    mtls_allowed_fingerprints: List[str] = Field(default_factory=list)

    # --- readiness -------------------------------------------------------
    allow_empty_pack_set: bool = False

    # --- local web UI ----------------------------------------------------
    # Serves the UI at /ui and the sample-pack tour API at /v1/samples. Off by
    # default; `regulog ui` turns it on and binds to 127.0.0.1.
    ui_enabled: bool = False

    # --- CORS ------------------------------------------------------------
    cors_origins: List[str] = Field(default_factory=list)


__all__ = ["ServerSettings"]
