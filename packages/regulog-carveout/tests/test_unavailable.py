"""Without carveout, selecting a carveout pack fails with an install hint, never a verdict."""

from __future__ import annotations

import sys

import pytest


@pytest.fixture
def no_carveout(monkeypatch):
    monkeypatch.setitem(sys.modules, "carveout", None)  # `import carveout` raises ImportError


def test_require_carveout_raises_with_hint(no_carveout):
    from regulog_carveout import CarveoutUnavailable, require_carveout
    from regulog_core import RulePackUnavailable

    with pytest.raises(CarveoutUnavailable) as exc_info:
        require_carveout()
    assert isinstance(exc_info.value, RulePackUnavailable)
    assert "regulog[carveout]" in str(exc_info.value)


def test_rules_pack_selector_raises_with_hint(no_carveout):
    from regulog_core import RulePackUnavailable, get_rule_pack

    with pytest.raises(RulePackUnavailable) as exc_info:
        get_rule_pack("carveout:uk-financial-promotion")
    assert "regulog[carveout]" in exc_info.value.hint


def test_cli_exits_3_with_install_hint(no_carveout):
    from typer.testing import CliRunner

    from regulog_cli.app import app

    result = CliRunner().invoke(app, [
        "verify", "--json", "--rules-pack", "carveout:uk-financial-promotion",
        "--scenario", "Buy Bitcoin", "--client", '{"is_retail": true}'])
    assert result.exit_code == 3, result.output
    assert "carveout" in result.output


def test_pack_list_is_empty_without_carveout(no_carveout):
    from regulog_carveout.registry import list_pack_ids

    assert list_pack_ids() == []
