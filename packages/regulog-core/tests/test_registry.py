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
