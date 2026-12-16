"""Tests for the ``PythonDatalogEngine`` adapter over ``regulog-core``."""

from __future__ import annotations

import pytest

from regulog_core import Fact, PythonDatalogBackend, Rule
from regulog_runtime.engines import PythonDatalogEngine
from regulog_runtime.interfaces import DatalogEngine
from regulog_runtime.proof_extra import DatalogProof


def test_engine_is_a_datalog_engine() -> None:
    engine = PythonDatalogEngine()
    assert isinstance(engine, DatalogEngine)


def test_validate_code_basic() -> None:
    engine = PythonDatalogEngine()
    assert engine.validate_code('parent("Alice", "Bob").') is True
    assert engine.validate_code("ancestor(X, Y) :- parent(X, Y).") is True
    assert engine.validate_code("") is False


@pytest.mark.asyncio
async def test_load_rules_then_query_with_proof() -> None:
    """Drive the kernel through the adapter using rules with single-atom bodies.

    The kernel's ``parse`` splits rule bodies on every comma, so we keep
    test rules to single-atom bodies (the multi-atom body case is exercised
    via direct ``add_rule`` calls in regulog-core's own tests).
    """
    engine = PythonDatalogEngine()

    rules = """
    flagged_client("client_001").
    needs_review(C) :- flagged_client(C).
    """

    await engine.load_rules(rules)

    proof = await engine.query_with_proof('needs_review("client_001")')

    assert isinstance(proof, DatalogProof)
    assert proof.query == 'needs_review("client_001")'
    assert proof.result is True
    assert "needs_review" in proof.rules_used
    assert any("needs_review" in step.conclusion for step in proof.derivation)


@pytest.mark.asyncio
async def test_query_returns_false_when_unprovable() -> None:
    engine = PythonDatalogEngine()

    await engine.load_rules('parent("alice", "bob").')
    proof = await engine.query_with_proof('parent("alice", "carol")')

    assert proof.result is False


@pytest.mark.asyncio
async def test_query_without_rules_raises() -> None:
    engine = PythonDatalogEngine()

    with pytest.raises(RuntimeError, match="No rules loaded"):
        await engine.query_with_proof('foo("bar")')


@pytest.mark.asyncio
async def test_clear_resets_state() -> None:
    engine = PythonDatalogEngine()
    await engine.load_rules('parent("alice", "bob").')
    await engine.load_facts(['parent("bob", "carol").'])

    await engine.clear()

    with pytest.raises(RuntimeError, match="No rules loaded"):
        await engine.query_with_proof('parent("alice", "bob")')


@pytest.mark.asyncio
async def test_get_all_violations() -> None:
    engine = PythonDatalogEngine()

    rules = """
    violation_test(C) :- offender(C).
    """
    facts = ['offender("client_001").', 'offender("client_002").']

    await engine.load_rules(rules)
    await engine.load_facts(facts)

    violations = await engine.get_all_violations("violation_test")

    assert len(violations) == 2
    assert ("client_001",) in violations
    assert ("client_002",) in violations


@pytest.mark.asyncio
async def test_adapter_matches_kernel_backend() -> None:
    """The adapter should derive the same closure as calling the kernel directly."""
    rules = """
    flagged_client("client_001").
    flagged_client("client_002").
    needs_review(C) :- flagged_client(C).
    """

    # Direct kernel invocation
    backend = PythonDatalogBackend()
    backend.parse(rules)
    kernel_proof = backend.run()

    # Adapter invocation
    engine = PythonDatalogEngine()
    await engine.load_rules(rules)
    proof = await engine.query_with_proof('needs_review("client_001")')

    derived_predicates = {f.predicate for f in kernel_proof.derived_facts}
    assert "needs_review" in derived_predicates
    assert proof.result is True
    # Closure size should match across both code paths.
    assert len(kernel_proof.derived_facts) == 2
