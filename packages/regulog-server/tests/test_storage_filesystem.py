"""FileSystemProofStore — round-trip put/get/list."""

from __future__ import annotations

import pytest

from regulog_server.storage.proofs import proof_store_from_url


@pytest.mark.asyncio
async def test_put_get_round_trip(tmp_path):
    store = proof_store_from_url(f"fs://{tmp_path}/p")
    record = {"proof_id": "regulog-TEST-001", "compliant": False, "evaluated_at": "2026-04-30"}
    proof_id = await store.put(record)
    assert proof_id == "regulog-TEST-001"
    fetched = await store.get("regulog-TEST-001")
    assert fetched is not None
    assert fetched["proof_id"] == "regulog-TEST-001"


@pytest.mark.asyncio
async def test_get_missing_returns_none(tmp_path):
    store = proof_store_from_url(f"fs://{tmp_path}/p")
    assert await store.get("regulog-NOPE") is None


@pytest.mark.asyncio
async def test_list_returns_persisted(tmp_path):
    store = proof_store_from_url(f"fs://{tmp_path}/p")
    for i in range(3):
        await store.put({"proof_id": f"REGULOG-{i:03d}", "compliant": True})
    listed = await store.list(limit=10)
    assert len(listed) == 3
