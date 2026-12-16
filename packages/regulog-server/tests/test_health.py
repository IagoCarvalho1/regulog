"""Health, readiness, and metrics endpoints."""

from __future__ import annotations


def test_healthz(client):
    r = client.get("/v1/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_readyz(client):
    r = client.get("/v1/readyz")
    assert r.status_code == 200


def test_readyz_without_packs_is_unavailable(app, client):
    app.state.rule_packs = {}
    r = client.get("/v1/readyz")
    assert r.status_code == 503


def test_metrics_returns_prometheus_exposition(client):
    r = client.get("/v1/metrics")
    assert r.status_code == 200
    text = r.text
    # Smoke check Prometheus exposition format.
    assert "# HELP" in text or "# TYPE" in text or text == ""
