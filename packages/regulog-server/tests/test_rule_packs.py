"""Rule-pack discovery endpoints."""

from __future__ import annotations


class TestRulePacks:
    def test_list_returns_array(self, client):
        r = client.get("/v1/rule-packs")
        assert r.status_code == 200
        body = r.json()
        assert "packs" in body
        assert isinstance(body["packs"], list)
        # The stub pack injected by conftest must be discoverable.
        ids = {p["id"] for p in body["packs"]}
        assert "test/sample-pack" in ids

    def test_show_pack_metadata(self, client):
        r = client.get("/v1/rule-packs/test/sample-pack")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["id"] == "test/sample-pack"
        assert body["rules_count"] == 1
        # The shape is whatever the pack factory returned, dehydrated to JSON.

    def test_show_unknown_pack_returns_404(self, client):
        r = client.get("/v1/rule-packs/nonexistent/v0")
        assert r.status_code == 404


class TestRegimes:
    def test_regimes_returns_jurisdictions(self, client):
        r = client.get("/v1/regimes")
        assert r.status_code == 200
        # Either a list or dict — implementation choice. Smoke check the type.
        body = r.json()
        assert isinstance(body, (list, dict))
