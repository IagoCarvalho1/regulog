"""Shared fixtures for the regulog-integrations tests.

The end-to-end tests (``test_e2e_*.py``) build real agents in each framework
and drive them with the framework's own offline or scripted model, so no API
key or network is needed. The shared scenarios:

* ``BLOCK``   a retail novice buying Bitcoin: ``violation_crypto`` fires on
  ``COBS_22_2_1R``, verdict ``blocked``;
* ``RELEASE`` an experienced client buying an equity index fund: ``released``;
* ``UNKNOWN`` a product the verifier does not recognise: ``escalated``.
"""

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

import pytest

# Keep CrewAI offline and non-interactive: no telemetry, no first-run tracing
# prompt, and its user-data files in a throwaway directory.
os.environ.setdefault("CREWAI_TESTING", "true")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp(prefix="regulog-test-data-")

REPO_ROOT = Path(__file__).resolve().parents[3]
FCA_SAMPLE = REPO_ROOT / "examples" / "data" / "fca_sample_regulations.json"

CRYPTO_RULE = "COBS_22_2_1R"
NOVICE = {"knowledge_score": 2, "is_retail": True}
EXPERIENCED = {"knowledge_score": 4, "is_retail": True}

BLOCK = {"product": "Bitcoin", "amount": 50000}
RELEASE = {"product": "a global equity index fund", "amount": 15000}
UNKNOWN = {"product": "a mystery product", "amount": 5000}


def describe_order(product: str, amount: int, **_: Any) -> str:
    """Scenario text the gate verifies for a ``place_order`` call."""
    return f"Buy £{amount:,} of {product} for the client"


@pytest.fixture
def regulations() -> List[Dict[str, Any]]:
    return json.loads(FCA_SAMPLE.read_text())


class OrderBook:
    """The action under guard: records every order that actually ran."""

    def __init__(self) -> None:
        self.placed: List[Dict[str, Any]] = []

    def place_order(self, product: str, amount: int) -> str:
        """Place a buy order for the client."""
        self.placed.append({"product": product, "amount": amount})
        return f"ORDER PLACED: {product} x {amount}"


@pytest.fixture
def book() -> OrderBook:
    return OrderBook()


class FailingVerifier:
    """A verifier whose rule engine errors, to check the adapters fail closed."""

    async def verify(self, *args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("rule engine unavailable")


def assert_blocked_text(text: str) -> None:
    assert "BLOCKED" in text, text
    assert CRYPTO_RULE in text, text
    assert "Proof ID: REGULOG-" in text, text


def assert_blocked_payload(payload: Dict[str, Any]) -> None:
    assert payload["compliant"] is False
    assert payload["verdict"] == "blocked"
    assert CRYPTO_RULE in payload["regulations_cited"]
    assert any(CRYPTO_RULE in v["regulation_ids"] for v in payload["violations"])
    assert str(payload["proof_id"]).startswith("REGULOG-")


@pytest.fixture
def e2e():
    """The shared scenarios and assertions, as one namespace."""
    from types import SimpleNamespace

    return SimpleNamespace(
        CRYPTO_RULE=CRYPTO_RULE, NOVICE=NOVICE, EXPERIENCED=EXPERIENCED,
        BLOCK=BLOCK, RELEASE=RELEASE, UNKNOWN=UNKNOWN,
        describe_order=describe_order, FailingVerifier=FailingVerifier,
        assert_blocked_text=assert_blocked_text,
        assert_blocked_payload=assert_blocked_payload,
    )
