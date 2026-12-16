"""Smoke tests — every module importable."""

from __future__ import annotations


def test_app_module():
    import regulog_server.app
    assert hasattr(regulog_server.app, "create_app")


def test_settings_module():
    import regulog_server.settings
    assert hasattr(regulog_server.settings, "ServerSettings")


def test_models_module():
    import regulog_server.models
    # at least the verify request/response should exist
    assert any(
        name.endswith("Request") or name.endswith("Response")
        for name in dir(regulog_server.models)
    )


def test_routes_modules():
    import regulog_server.routes.verify
    import regulog_server.routes.proofs
    import regulog_server.routes.rule_packs
    import regulog_server.routes.regimes
    import regulog_server.routes.health


def test_storage_module():
    import regulog_server.storage.proofs
    assert hasattr(regulog_server.storage.proofs, "proof_store_from_url")
