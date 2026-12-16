"""ComplianceGate and the shared helpers, with the real verifier (no framework)."""

import asyncio

import pytest

from regulog_core import ComplianceVerifier
from regulog_integrations.base import (
    ComplianceBlocked,
    ComplianceGate,
    format_verdict,
    verify_payload,
)


def test_guard_blocks_releases_and_fails_closed(regulations, book, e2e):
    gate = ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE)
    place = gate.guard(book.place_order, describe=e2e.describe_order)

    e2e.assert_blocked_text(place(**e2e.BLOCK))
    e2e.assert_blocked_payload(gate.decisions[-1])
    assert book.placed == []

    gate.client_profile = e2e.EXPERIENCED
    assert place(**e2e.RELEASE).startswith("ORDER PLACED")
    assert gate.decisions[-1]["verdict"] == "released"
    assert book.placed == [e2e.RELEASE]

    out = place(**e2e.UNKNOWN)
    assert "ESCALATED" in out and "not recognised" in out
    assert len(book.placed) == 1


def test_guard_keeps_signature_and_docstring(regulations, book):
    import inspect

    place = ComplianceGate(regulations=regulations).guard(book.place_order)
    assert place.__name__ == "place_order"
    assert place.__doc__ == book.place_order.__doc__
    assert list(inspect.signature(place).parameters) == ["product", "amount"]


def test_guard_fails_closed_on_verifier_error(book, e2e):
    gate = ComplianceGate(verifier=e2e.FailingVerifier(), regulations=[{"id": "X", "text": "x"}])
    out = gate.guard(book.place_order, describe=e2e.describe_order)(**e2e.RELEASE)
    assert "ESCALATED" in out and "rule engine unavailable" in out
    assert book.placed == []


def test_guard_fails_closed_when_describe_raises(regulations, book):
    def broken(**_):
        raise KeyError("amount")

    out = ComplianceGate(regulations=regulations).guard(book.place_order, describe=broken)(
        product="Bitcoin", amount=1,
    )
    assert "could not describe the action" in out
    assert book.placed == []


def test_guard_raise_mode(regulations, book, e2e):
    gate = ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE, on_block="raise")
    with pytest.raises(ComplianceBlocked) as exc:
        gate.guard(book.place_order, describe=e2e.describe_order)(**e2e.BLOCK)
    e2e.assert_blocked_payload(exc.value.payload)


@pytest.mark.asyncio
async def test_async_guard_inside_running_loop(regulations, e2e):
    gate = ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE)
    ran = []

    @gate.guard(describe=e2e.describe_order)
    async def place(product: str, amount: int) -> str:
        ran.append(product)
        return "ok"

    e2e.assert_blocked_text(await place(**e2e.BLOCK))
    assert ran == []
    # the sync check also works from inside a running loop
    assert gate.check("Buy £1,000 of Bitcoin")["verdict"] == "blocked"


@pytest.mark.asyncio
async def test_verify_payload_fails_closed_on_bad_input(regulations):
    v = ComplianceVerifier()
    empty = await verify_payload(v, "", {}, regulations)
    assert empty["compliant"] is False and empty["verdict"] == "escalated"
    bad_profile = await verify_payload(v, "Buy Bitcoin", "not a dict", regulations)
    assert bad_profile["compliant"] is False and bad_profile["verdict"] == "escalated"
    wrong_type = await verify_payload(v, "Buy Bitcoin", {"knowledge_score": "two"}, regulations)
    assert wrong_type["compliant"] is False


def test_format_verdict_cites_each_violation(regulations, e2e):
    payload = asyncio.run(verify_payload(
        ComplianceVerifier(), "Buy £50,000 of Bitcoin", e2e.NOVICE, regulations,
    ))
    e2e.assert_blocked_text(format_verdict(payload))


SUITABILITY_RULE = {
    "id": "COBS_9_2_1R",
    "text": "Suitability: a firm must take reasonable steps to ensure that a personal "
            "recommendation is suitable for the client, including their knowledge and "
            "experience.",
}


def test_verify_payload_escalates_when_knowledge_score_is_missing():
    """Issue #52: a tool call that leaves knowledge_score out is not released."""
    import asyncio

    from regulog_core import ComplianceVerifier
    from regulog_integrations.base import verify_payload

    payload = asyncio.run(verify_payload(
        ComplianceVerifier(), "Buy £50,000 of Bitcoin", {"is_retail": False},
        [SUITABILITY_RULE]))
    assert payload["verdict"] == "escalated"
    assert payload["compliant"] is False
    assert "knowledge_score" in payload["profile_defaults"]
