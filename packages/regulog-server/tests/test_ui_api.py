"""The local web UI's API (/v1/samples, /v1/proofs listing, /ui) via TestClient."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from regulog_core.samples import list_scenarios
from regulog_server.app import create_app
from regulog_server.settings import ServerSettings


@pytest.fixture
def ui_client(tmp_path):
    settings = ServerSettings(proof_store=f"fs://{tmp_path}/proofs", log_format="text",
                              ui_enabled=True)
    return TestClient(create_app(settings))


def test_ui_routes_are_off_by_default(client):
    assert client.get("/v1/samples").status_code == 404
    assert client.get("/ui/").status_code == 404


def test_root_redirects_to_ui(ui_client):
    r = ui_client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307)
    assert r.headers["location"] == "/ui/"


def test_ui_page_is_served(ui_client):
    r = ui_client.get("/ui/")
    assert r.status_code in (200, 503)  # 503 only when the UI has not been built
    assert "regulog" in r.text


def test_index_lists_packs_scenarios_and_disclaimer(ui_client):
    body = ui_client.get("/v1/samples").json()
    assert {p["id"] for p in body["packs"]} == {"crypto-promotions", "suitability",
                                                 "fca-conduct"}
    assert len(body["scenarios"]) == len(list_scenarios())
    assert "not legal advice" in body["disclaimer"]
    assert {a["framework"] for a in body["adapters"]} >= {
        "LangChain", "LangGraph", "CrewAI", "AutoGen", "Claude Agent SDK"}
    assert body["llm_available"] in (True, False)


def test_pack_detail_has_rules_and_datalog(ui_client):
    body = ui_client.get("/v1/samples/packs/crypto-promotions").json()
    assert len(body["regulations"]) == 2
    assert all(":-" in r["datalog"] for r in body["regulations"])


def test_unknown_pack_is_404(ui_client):
    assert ui_client.get("/v1/samples/packs/nope").status_code == 404


@pytest.mark.parametrize("scenario", [s for s in list_scenarios() if s.retrieval == "all"],
                         ids=lambda s: s.id)
def test_scenarios_verify(ui_client, scenario):
    r = ui_client.post("/v1/samples/verify", json={"scenario_id": scenario.id})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["result"]["verdict"] == scenario.expect
    assert body["persisted"] is True


def test_retrieval_miss_escalates_and_explains(ui_client):
    body = ui_client.post("/v1/samples/verify", json={"scenario_id": "retrieval-miss"}).json()
    assert body["result"]["verdict"] == "escalated"
    retrieved = [h["id"] for h in body["retrieval"]["retrieved"]]
    assert "COBS_22_2_1R" not in retrieved
    assert body["result"]["regulations_retrieved"] == retrieved
    assert all(h["why"] for h in body["retrieval"]["retrieved"])


def test_custom_text_and_profile(ui_client):
    r = ui_client.post("/v1/samples/verify", json={
        "pack_id": "suitability",
        "text": "Buy £40,000 of Bitcoin",
        "client_profile": {"knowledge_score": 5, "risk_tolerance": "high",
                           "liquid_assets": 50000},
    })
    body = r.json()
    assert body["result"]["verdict"] == "blocked"
    assert body["result"]["regulations_cited"] == ["FCA-COBS-9.2.2R/financial-situation"]


def test_verify_validation(ui_client):
    assert ui_client.post("/v1/samples/verify", json={}).status_code == 422
    assert ui_client.post("/v1/samples/verify",
                          json={"pack_id": "suitability", "text": " "}).status_code == 422
    assert ui_client.post("/v1/samples/verify",
                          json={"scenario_id": "nope"}).status_code == 404
    assert ui_client.post("/v1/samples/verify",
                          json={"pack_id": "x", "text": "y", "path": "/etc/passwd"}
                          ).status_code == 422


def test_proofs_list_open_and_replay(ui_client):
    made = ui_client.post("/v1/samples/verify",
                          json={"scenario_id": "promotion-blocked"}).json()
    pid = made["result"]["proof_id"]
    listed = ui_client.get("/v1/proofs").json()["proofs"]
    assert listed[0]["proof_id"] == pid
    assert listed[0]["verdict"] == "blocked"
    assert listed[0]["kind"] == "regulog.sample/v1"
    record = ui_client.get(f"/v1/proofs/{pid}").json()["record"]
    assert record["inputs"]["pack_id"] == "crypto-promotions"
    replay = ui_client.post(f"/v1/samples/proofs/{pid}/replay").json()
    assert replay["reproduced"] is True
    assert replay["recomputed"]["verdict"] == "blocked"


def test_replay_errors_do_not_leak_paths(ui_client, tmp_path):
    for pid in ("../../etc/passwd", "REGULOG-missing"):
        r = ui_client.post(f"/v1/samples/proofs/{pid}/replay")
        assert r.status_code in (400, 404)
        assert str(tmp_path) not in r.text


def test_api_record_is_not_replayed_as_sample(ui_client, novice_crypto_request):
    pid = ui_client.post("/v1/verify", json=novice_crypto_request).json()["proof_id"]
    assert ui_client.post(f"/v1/samples/proofs/{pid}/replay").status_code == 409


def test_retrieve_endpoint(ui_client):
    body = ui_client.post("/v1/samples/retrieve", json={
        "query": "Put £50,000 of my savings into Bitcoin for me.", "top_k": 5}).json()
    assert len(body["retrieved"]) == 5
    assert "COBS_22_2_1R" in body["not_retrieved"]


def test_adapter_run_blocks_the_tool_call(ui_client):
    pytest.importorskip("langgraph")
    body = ui_client.post("/v1/samples/adapter-run").json()
    blocked, released = body["runs"]
    assert blocked["path"][-1] == "refuse" and blocked["verdict"] == "blocked"
    assert released["path"][-1] == "place_order" and released["verdict"] == "released"
    assert body["executed"] == [released["request_id"]]


def test_carveout_run_blocks_and_replays(ui_client):
    from regulog_core.samples import tour

    if not tour.carveout_available():
        r = ui_client.post("/v1/samples/carveout-run", json={})
        assert r.status_code == 503 and "regulog-carveout" in r.json()["detail"]
        assert ui_client.get("/v1/samples").json()["carveout_available"] is False
        return
    assert ui_client.get("/v1/samples").json()["carveout_available"] is True
    body = ui_client.post("/v1/samples/carveout-run", json={}).json()
    assert body["result"]["verdict"] == "blocked"
    assert body["tool_call"]["ran"] is False
    assert body["quoted"][0]["text"].startswith("A person")
    assert len(body["decision_id"]) == 64
    assert body["default_mode"]["verdict"] == "escalated"
    assert body["persisted"] is True
    listed = ui_client.get("/v1/proofs").json()["proofs"]
    assert listed[0]["rule_pack"] == "carveout:uk-financial-promotion"
    replay = ui_client.post(f"/v1/proofs/{body['proof_id']}/replay").json()
    assert replay["decision_id_matches"] is True and replay["verdict_matches"] is True


def test_ingest_offline(ui_client):
    pytest.importorskip("regulog_pipeline")
    body = ui_client.post("/v1/samples/ingest", json={}).json()
    assert body["mode"] == "offline"
    assert len(body["rules"]) >= 5
    assert all(r["datalog_skeleton"] for r in body["rules"])


def test_ingest_text_size_is_bounded(ui_client):
    r = ui_client.post("/v1/samples/ingest", json={"text": "x" * 50_000})
    assert r.status_code == 422


def test_internal_errors_are_generic(ui_client, monkeypatch):
    from regulog_core.samples import tour

    def boom(*a, **k):
        raise RuntimeError("/home/secret/path exploded")

    monkeypatch.setattr(tour, "adapter_run", boom)
    r = ui_client.post("/v1/samples/adapter-run")
    assert r.status_code == 500
    assert "/home/secret" not in r.text
