"""mtls auth mode: the trust model for a forwarded X-Client-Cert (issue #6)."""

from __future__ import annotations

import base64
import hashlib
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from regulog_server.app import create_app
from regulog_server.middleware.auth import cert_fingerprint
from regulog_server.settings import ServerSettings

PROXY = ("10.0.0.5", 40000)
OUTSIDER = ("203.0.113.9", 40000)

# Not a real certificate: the fingerprint is computed over the DER bytes, so
# any base64 payload exercises the pinning logic.
DER = b"regulog-test-certificate"
PEM = (
    "-----BEGIN CERTIFICATE-----\n"
    + base64.b64encode(DER).decode()
    + "\n-----END CERTIFICATE-----\n"
)
FP = hashlib.sha256(DER).hexdigest()


def _client(tmp_path, peer, **overrides):
    settings = ServerSettings(
        proof_store=f"fs://{tmp_path}/proofs",
        log_format="text",
        auth_mode="mtls",
        **overrides,
    )
    return TestClient(create_app(settings), client=peer)


def test_header_from_untrusted_peer_is_rejected(tmp_path):
    """Regression for #6: setting the header yourself is not enough."""
    c = _client(tmp_path, OUTSIDER, mtls_trusted_proxies=["10.0.0.0/24"])
    r = c.get("/v1/rule-packs", headers={"X-Client-Cert": "x"})
    assert r.status_code == 401


def test_mtls_without_trusted_proxies_refuses_everything(tmp_path):
    c = _client(tmp_path, PROXY)
    r = c.get("/v1/rule-packs", headers={"X-Client-Cert": "x"})
    assert r.status_code == 500
    assert "mtls_trusted_proxies" in r.json()["detail"]


def test_header_from_trusted_proxy_is_accepted(tmp_path):
    c = _client(tmp_path, PROXY, mtls_trusted_proxies=["10.0.0.0/24"])
    assert c.get("/v1/rule-packs", headers={"X-Client-Cert": "x"}).status_code == 200


def test_trusted_proxy_without_cert_is_rejected(tmp_path):
    c = _client(tmp_path, PROXY, mtls_trusted_proxies=["10.0.0.5"])
    assert c.get("/v1/rule-packs").status_code == 401


def test_health_stays_public(tmp_path):
    c = _client(tmp_path, OUTSIDER, mtls_trusted_proxies=["10.0.0.5"])
    assert c.get("/v1/healthz").status_code == 200


@pytest.mark.parametrize("secret,status", [("s3cret", 200), ("wrong", 401), (None, 401)])
def test_proxy_secret(tmp_path, secret, status):
    c = _client(tmp_path, PROXY, mtls_trusted_proxies=["10.0.0.5"],
                mtls_proxy_secret="s3cret")
    headers = {"X-Client-Cert": "x"}
    if secret is not None:
        headers["X-Regulog-Proxy-Secret"] = secret
    assert c.get("/v1/rule-packs", headers=headers).status_code == status


def test_fingerprint_pinning(tmp_path):
    colon_fp = ":".join(FP[i:i + 2] for i in range(0, len(FP), 2)).upper()
    c = _client(tmp_path, PROXY, mtls_trusted_proxies=["10.0.0.5"],
                mtls_allowed_fingerprints=[colon_fp])
    ok = c.get("/v1/rule-packs", headers={"X-Client-Cert": quote(PEM)})
    assert ok.status_code == 200
    other = PEM.replace(base64.b64encode(DER).decode(), base64.b64encode(b"other").decode())
    assert c.get("/v1/rule-packs", headers={"X-Client-Cert": quote(other)}).status_code == 401
    assert c.get("/v1/rule-packs", headers={"X-Client-Cert": "garbage"}).status_code == 401


def test_cert_fingerprint_parses_escaped_pem():
    assert cert_fingerprint(quote(PEM)) == FP
    assert cert_fingerprint("not a cert") is None
