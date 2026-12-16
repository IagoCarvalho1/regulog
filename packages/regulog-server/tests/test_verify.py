"""POST /v1/verify and POST /v1/verify:batch tests."""

from __future__ import annotations


class TestVerifyEndpoint:
    def test_novice_crypto_is_non_compliant(self, client, novice_crypto_request):
        r = client.post("/v1/verify", json=novice_crypto_request)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["compliant"] is False
        assert body["violations"]
        assert body["proof_id"].startswith("REGULOG-")
        assert body["regulations_cited"]

    def test_experienced_equity_is_compliant(self, client, experienced_equity_request):
        r = client.post("/v1/verify", json=experienced_equity_request)
        assert r.status_code == 200, r.text
        assert r.json()["compliant"] is True

    def test_missing_required_fields_returns_422(self, client):
        r = client.post("/v1/verify", json={})
        assert r.status_code == 422

    def test_unknown_rule_pack_returns_404_or_503(self, client):
        r = client.post(
            "/v1/verify",
            json={
                "scenario": "anything",
                "client_profile": {"knowledge_score": 3},
                "rules_pack": "nonexistent/pack-v0",
            },
        )
        assert r.status_code in (404, 503)


class TestBatchEndpoint:
    def test_batch_returns_one_result_per_request(
        self, client, novice_crypto_request, experienced_equity_request
    ):
        r = client.post(
            "/v1/verify:batch",
            json={"requests": [novice_crypto_request, experienced_equity_request]},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert "results" in body
        assert len(body["results"]) == 2
        assert body["results"][0]["compliant"] is False
        assert body["results"][1]["compliant"] is True

    def test_empty_batch(self, client):
        r = client.post("/v1/verify:batch", json={"requests": []})
        assert r.status_code == 200
        assert r.json()["results"] == []
