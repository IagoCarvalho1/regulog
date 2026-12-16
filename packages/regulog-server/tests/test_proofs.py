"""Proof persistence + replay endpoints."""

from __future__ import annotations


class TestProofs:
    def test_round_trip_persist_then_fetch(self, client, novice_crypto_request):
        # Persist
        novice_crypto_request["persist"] = True
        verify_resp = client.post("/v1/verify", json=novice_crypto_request)
        assert verify_resp.status_code == 200, verify_resp.text
        proof_id = verify_resp.json()["proof_id"]

        # Fetch back
        fetch_resp = client.get(f"/v1/proofs/{proof_id}")
        assert fetch_resp.status_code == 200, fetch_resp.text
        record = fetch_resp.json()
        assert record["proof_id"] == proof_id

    def test_unknown_proof_returns_404(self, client):
        r = client.get("/v1/proofs/regulog-NOPE-123")
        assert r.status_code == 404

    def test_replay_reproduces_verdict(self, client, novice_crypto_request):
        novice_crypto_request["persist"] = True
        verify_resp = client.post("/v1/verify", json=novice_crypto_request)
        assert verify_resp.status_code == 200
        proof_id = verify_resp.json()["proof_id"]

        replay_resp = client.post(f"/v1/proofs/{proof_id}/replay")
        assert replay_resp.status_code == 200, replay_resp.text
        body = replay_resp.json()
        assert "verdict_matches" in body
        assert body["verdict_matches"] is True
