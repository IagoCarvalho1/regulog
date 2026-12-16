"""Tests for core type primitives."""

from __future__ import annotations

from regulog_core.types import DatalogProof, DerivationStep, Fact, Rule


class TestFact:
    def test_equality_and_hash(self):
        a = Fact("p", ("x", "y"))
        b = Fact("p", ("x", "y"))
        c = Fact("p", ("x", "z"))
        assert a == b
        assert hash(a) == hash(b)
        assert a != c

    def test_repr_round_trips(self):
        f = Fact("client_profile", ("3", "50000", "35", "medium", "retail"))
        assert "client_profile" in repr(f)
        assert "retail" in repr(f)


class TestRule:
    def test_repr(self):
        rule = Rule(
            head=Fact("violation", ("CLIENT",)),
            body=[Fact("is_high_risk", ("true",))],
            source="COBS_22_6_2R",
        )
        s = repr(rule)
        assert "violation" in s
        assert "is_high_risk" in s

    def test_source_is_optional(self):
        rule = Rule(head=Fact("foo", ()), body=[])
        assert rule.source == ""


class TestDatalogProof:
    def test_to_dict_serialises(self):
        proof = DatalogProof(
            facts={Fact("a", ())},
            derived_facts={Fact("b", ())},
            violations=[{"predicate": "violation_x", "args": [], "message": "..."}],
            derivation_steps=[],
        )
        d = proof.to_dict()
        assert "facts" in d and "derived_facts" in d
        assert d["violations"][0]["predicate"] == "violation_x"


class TestDerivationStep:
    def test_to_dict(self):
        step = DerivationStep(
            rule="violation(C) :- is_high_risk(true).",
            substitution={"C": "CLIENT"},
            derived="violation(CLIENT).",
        )
        d = step.to_dict()
        assert d["rule"].startswith("violation(C)")
        assert d["substitution"] == {"C": "CLIENT"}
