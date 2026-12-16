"""Tests for ``regulog_core.provenance``."""

from __future__ import annotations

import json

import pytest

from regulog_core import (
    Fact,
    Rule,
    content_hash_rule_pack,
    make_proof_record,
    read_proof,
    write_proof,
)


SAMPLE_REGS = [
    {"id": "X1", "title": "X", "text": "...", "domain": "fs",
     "rule_type": "mandatory", "authority": "FCA"},
]


class TestRulePackHashing:
    def test_hash_is_stable_across_calls(self):
        a = content_hash_rule_pack(regulations=SAMPLE_REGS)
        b = content_hash_rule_pack(regulations=SAMPLE_REGS)
        assert a == b
        assert len(a) == 64  # SHA-256 hex

    def test_hash_changes_on_regulation_change(self):
        a = content_hash_rule_pack(regulations=SAMPLE_REGS)
        b = content_hash_rule_pack(regulations=[{**SAMPLE_REGS[0], "text": "different"}])
        assert a != b

    def test_hash_changes_on_rule_change(self):
        rules_a = [Rule(head=Fact("v", ("X",)), body=[Fact("a", ())], source="X1")]
        rules_b = [Rule(head=Fact("v", ("X",)), body=[Fact("b", ())], source="X1")]
        ha = content_hash_rule_pack(regulations=SAMPLE_REGS, rules=rules_a)
        hb = content_hash_rule_pack(regulations=SAMPLE_REGS, rules=rules_b)
        assert ha != hb

    def test_hash_dict_key_order_insensitive(self):
        regs_a = [{"id": "X1", "title": "T", "text": "..."}]
        regs_b = [{"text": "...", "title": "T", "id": "X1"}]
        assert content_hash_rule_pack(regulations=regs_a) == content_hash_rule_pack(regulations=regs_b)


class TestProofRecord:
    def test_make_proof_record_minimal(self):
        rec = make_proof_record(
            inputs={"client": {"id": "C1"}},
            verdict={"compliant": True, "violations": []},
            rule_pack_digests={"uk_fca": "abc123"},
        )
        assert rec["proof_id"].startswith("REGULOG-")
        assert rec["regulog_version"] == "0.3.0"
        assert rec["inputs"]["client"]["id"] == "C1"
        assert rec["rule_pack_digests"]["uk_fca"] == "abc123"

    def test_record_round_trip_via_disk(self, tmp_path):
        rec = make_proof_record(
            inputs={"x": 1},
            verdict={"compliant": False, "violations": [{"predicate": "p"}]},
            rule_pack_digests={"pack": "xyz"},
        )
        path = write_proof(rec, tmp_path)
        assert path.exists()
        round = read_proof(path)
        assert round["proof_id"] == rec["proof_id"]
        assert round["verdict"]["compliant"] is False

    def test_explicit_proof_id_is_honoured(self):
        rec = make_proof_record(
            inputs={},
            verdict={},
            rule_pack_digests={},
            proof_id="CUSTOM-001",
        )
        assert rec["proof_id"] == "CUSTOM-001"
