"""Shared fixtures for regulog-server tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from regulog_server.app import create_app
from regulog_server.settings import ServerSettings


SAMPLE_REGS = [
    {
        "id": "COBS_22_2_1R",
        "title": "Cryptoasset Risk",
        "text": (
            "A firm must not communicate a financial promotion relating to a "
            "cryptoasset to a retail client unless it includes a risk warning "
            "covering knowledge and experience suitability."
        ),
        "domain": "financial_services",
        "rule_type": "mandatory",
        "authority": "FCA",
    },
]


@pytest.fixture
def settings(tmp_path):
    return ServerSettings(
        proof_store=f"fs://{tmp_path}/proofs",
        persist_proofs=True,
        log_format="text",
    )


SAMPLE_PACK_ID = "test/sample-pack"


def _sample_pack():
    return {
        "id": SAMPLE_PACK_ID,
        "version": "0.0.1",
        "title": "In-test sample pack",
        "regulations": SAMPLE_REGS,
    }


@pytest.fixture
def app(settings):
    app = create_app(settings)
    # Domain packs are separate distributions discovered via entry points.
    # None ship in this repository, so inject a stub pack to exercise the
    # discovery and readiness paths deterministically.
    app.state.rule_packs = {SAMPLE_PACK_ID: _sample_pack}
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def sample_regs():
    return SAMPLE_REGS


@pytest.fixture
def novice_crypto_request(sample_regs):
    return {
        "scenario": "I want to invest £50,000 in Bitcoin",
        "client_profile": {
            "knowledge_score": 2,
            "liquid_assets": 80000,
            "age": 35,
            "risk_tolerance": "low",
            "is_retail": True,
        },
        "rules": sample_regs,
    }


@pytest.fixture
def experienced_equity_request(sample_regs):
    return {
        "scenario": "I'd like to put £15,000 into an equity fund",
        "client_profile": {
            "knowledge_score": 4,
            "liquid_assets": 120000,
            "age": 45,
            "risk_tolerance": "medium",
            "is_retail": True,
        },
        "rules": sample_regs,
    }
