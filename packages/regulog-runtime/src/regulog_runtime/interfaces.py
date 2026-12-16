"""Abstract base classes for regulog runtime execution engines.

Defines the contracts that every reasoning backend in the regulog toolkit
honours:

* :class:`ExecutionEngine` — the universal base interface (all engines).
* :class:`DatalogEngine` — Datalog reasoners that emit a
  :class:`regulog_runtime.proof_extra.DatalogProof`.
* :class:`AuditTrailEngine` — audit-trail interpreters that emit a
  :class:`regulog_runtime.proof_extra.ExecutionTrace`.

Concrete implementations live under :mod:`regulog_runtime.engines`. The
in-process kernel reasoner (`regulog_core.PythonDatalogBackend`) is wrapped
by :class:`regulog_runtime.engines.PythonDatalogEngine` to fit this contract
without adding dependencies to the kernel.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List

from regulog_runtime.proof_extra import DatalogProof, ExecutionTrace


class ExecutionEngine(ABC):
    """Base interface for all execution engines.

    All regulog engines (Datalog, Squirrel, future engines) implement this
    base interface, providing common functionality.
    """

    @abstractmethod
    async def execute(self, code: str, context: Dict[str, Any]) -> Any:
        """Execute code in the given context, returning an engine-specific result."""

    @abstractmethod
    def validate_code(self, code: str) -> bool:
        """Validate code syntax before execution."""

    @abstractmethod
    def get_version(self) -> str:
        """Return engine version string for the audit trail."""


class DatalogEngine(ExecutionEngine):
    """Interface for Datalog execution engines.

    Concrete implementations:

    * :class:`regulog_runtime.engines.souffle.SouffleDatalogEngine`
    * :class:`regulog_runtime.engines.PythonDatalogEngine` — adapter over
      ``regulog_core.PythonDatalogBackend``.
    * Future: differential Datalog, LogicBlox, etc.
    """

    @abstractmethod
    async def load_rules(self, rules: str) -> None:
        """Load the Datalog logic program."""

    @abstractmethod
    async def load_facts(self, facts: List[str]) -> None:
        """Load the ground fact database."""

    @abstractmethod
    async def query(self, query: str) -> bool:
        """Execute a query, returning True if it succeeds."""

    @abstractmethod
    async def query_with_proof(self, query: str) -> DatalogProof:
        """Execute a query and return a complete proof with derivation."""

    @abstractmethod
    async def get_all_violations(self, violation_predicate: str) -> List[tuple]:
        """Query for all instances of a violation predicate."""

    @abstractmethod
    async def clear(self) -> None:
        """Clear all loaded rules and facts."""


class AuditTrailEngine(ExecutionEngine):
    """Interface for audit-trail execution engines.

    Concrete implementations:

    * :class:`regulog_runtime.engines.squirrel.SquirrelAuditEngine`
    * Future: pure-Python audit engine, JavaScript audit engine, etc.
    """

    @abstractmethod
    async def execute_function(
        self,
        code: str,
        function_name: str,
        args: List[Any],
    ) -> ExecutionTrace:
        """Execute a function and capture the full execution trace."""

    @abstractmethod
    def capture_output(self) -> str:
        """Return stdout captured from the most recent execution."""

    @abstractmethod
    async def clear(self) -> None:
        """Clear execution state."""


# Type aliases preserved from the legacy module for backwards source-level
# compatibility with code that referred to ``SouffleEngine`` / ``SquirrelEngine``
# as abstract type hints.
SouffleEngine = DatalogEngine
SquirrelEngine = AuditTrailEngine


__all__ = [
    "ExecutionEngine",
    "DatalogEngine",
    "AuditTrailEngine",
    "SouffleEngine",
    "SquirrelEngine",
]
