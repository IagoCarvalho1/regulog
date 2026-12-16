"""Tests for the rule-pack entry-point registry."""

from __future__ import annotations

import pytest

from regulog_core import discover_rule_packs, get_rule_pack


class TestRegistry:
    def test_discover_returns_dict(self):
        out = discover_rule_packs()
        assert isinstance(out, dict)
        # No domain pack is installed in this test env yet — empty is fine.
        for name, factory in out.items():
            assert callable(factory)

    def test_get_rule_pack_raises_for_unknown(self):
        with pytest.raises(KeyError) as exc_info:
            get_rule_pack("not-a-real-pack/v0")
        assert "not-a-real-pack/v0" in str(exc_info.value)


class TestBackends:
    def test_split_pack_ref(self):
        from regulog_core._registry import split_pack_ref

        assert split_pack_ref("carveout:uk-financial-promotion") == (
            "carveout", "uk-financial-promotion")
        assert split_pack_ref("example/my-pack") == (None, "example/my-pack")
        assert split_pack_ref("carveout:") == (None, "carveout:")

    def test_scheme_goes_to_its_backend(self, monkeypatch):
        from regulog_core import _registry

        calls = []
        monkeypatch.setattr(_registry, "discover_rule_pack_backends",
                            lambda: {"demo": lambda pid: calls.append(pid) or {"id": pid}})
        assert get_rule_pack("demo:pack-1") == {"id": "pack-1"}
        assert calls == ["pack-1"]

    def test_known_backend_missing_gives_install_hint(self, monkeypatch):
        from regulog_core import RulePackUnavailable, _registry

        monkeypatch.setattr(_registry, "discover_rule_pack_backends", lambda: {})
        with pytest.raises(RulePackUnavailable) as exc_info:
            get_rule_pack("carveout:uk-financial-promotion")
        assert "regulog[carveout]" in exc_info.value.hint
        assert isinstance(exc_info.value, KeyError)

    def test_unknown_backend_is_a_key_error(self, monkeypatch):
        from regulog_core import RulePackUnavailable, _registry

        monkeypatch.setattr(_registry, "discover_rule_pack_backends", lambda: {})
        with pytest.raises(KeyError) as exc_info:
            get_rule_pack("nosuch:pack")
        assert not isinstance(exc_info.value, RulePackUnavailable)
