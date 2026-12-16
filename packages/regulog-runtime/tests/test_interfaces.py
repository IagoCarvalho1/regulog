"""ABC instantiation tests for the engine interfaces."""

from __future__ import annotations

import pytest

from regulog_runtime.interfaces import (
    AuditTrailEngine,
    DatalogEngine,
    ExecutionEngine,
)


def test_execution_engine_cannot_instantiate_directly() -> None:
    with pytest.raises(TypeError):
        ExecutionEngine()  # type: ignore[abstract]


def test_datalog_engine_cannot_instantiate_directly() -> None:
    with pytest.raises(TypeError):
        DatalogEngine()  # type: ignore[abstract]


def test_audit_trail_engine_cannot_instantiate_directly() -> None:
    with pytest.raises(TypeError):
        AuditTrailEngine()  # type: ignore[abstract]


def test_partial_implementation_still_abstract() -> None:
    """Subclasses that omit any abstract method remain abstract."""

    class HalfDatalog(DatalogEngine):
        async def execute(self, code, context):  # type: ignore[override]
            return None

        def validate_code(self, code: str) -> bool:  # type: ignore[override]
            return True

        def get_version(self) -> str:  # type: ignore[override]
            return "half"

        # missing load_rules / load_facts / query / query_with_proof / etc.

    with pytest.raises(TypeError):
        HalfDatalog()  # type: ignore[abstract]


def test_full_implementation_can_instantiate() -> None:
    """A subclass implementing every abstract method instantiates fine."""

    class FullDatalog(DatalogEngine):
        async def execute(self, code, context):  # type: ignore[override]
            return None

        def validate_code(self, code: str) -> bool:  # type: ignore[override]
            return True

        def get_version(self) -> str:  # type: ignore[override]
            return "full"

        async def load_rules(self, rules: str) -> None:  # type: ignore[override]
            return None

        async def load_facts(self, facts):  # type: ignore[override]
            return None

        async def query(self, query: str) -> bool:  # type: ignore[override]
            return False

        async def query_with_proof(self, query: str):  # type: ignore[override]
            from regulog_runtime.proof_extra import DatalogProof

            return DatalogProof(query=query, result=False)

        async def get_all_violations(self, violation_predicate: str):  # type: ignore[override]
            return []

        async def clear(self) -> None:  # type: ignore[override]
            return None

    instance = FullDatalog()
    assert isinstance(instance, DatalogEngine)
    assert isinstance(instance, ExecutionEngine)
