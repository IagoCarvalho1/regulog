"""Concrete reasoning engines for ``regulog-runtime``.

The package exports:

* :class:`SouffleDatalogEngine` — wraps the external Soufflé compiler.
* :class:`SquirrelAuditEngine` — wraps the Squirrel VM with a Python
  fallback.
* :class:`PythonDatalogEngine` — adapter that exposes the in-process
  :class:`regulog_core.PythonDatalogBackend` behind the
  :class:`regulog_runtime.interfaces.DatalogEngine` async ABC, so the kernel
  reasoner can be used anywhere a Datalog engine is required (tests, demos,
  embedded environments without Soufflé installed).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from regulog_core import PythonDatalogBackend
from regulog_core.types import DatalogProof as KernelDatalogProof  # noqa: F401

from regulog_runtime.engines.souffle import SouffleDatalogEngine
from regulog_runtime.engines.squirrel import SquirrelAuditEngine
from regulog_runtime.interfaces import DatalogEngine
from regulog_runtime.proof_extra import DatalogProof, DerivationStep


class PythonDatalogEngine(DatalogEngine):
    """Adapter that fits :class:`PythonDatalogBackend` into the async ABC.

    The kernel backend is a synchronous, in-process forward-chainer. This
    adapter exposes the same surface as the Soufflé engine — async methods,
    string-based fact loading, query-with-proof — by:

    1. Parsing string-form Datalog rules and facts through
       :meth:`PythonDatalogBackend.parse`.
    2. Running the kernel to fixpoint on every ``query``.
    3. Translating the kernel's
       :class:`regulog_core.types.DatalogProof` (forward-chained closure)
       into the engine-shaped
       :class:`regulog_runtime.proof_extra.DatalogProof` (named query with a
       boolean result and a derivation list).

    Useful for tests and embedded callers that want a Datalog engine without
    bringing in Soufflé.
    """

    def __init__(self) -> None:
        self._backend = PythonDatalogBackend()
        self._rules_text: Optional[str] = None
        self._facts_text: List[str] = []

    # -- ExecutionEngine surface ----------------------------------------

    async def execute(self, code: str, context: Dict[str, Any]) -> Any:
        await self.load_rules(code)
        if "facts" in context:
            await self.load_facts(context["facts"])
        if "query" in context:
            return await self.query(context["query"])
        return None

    def validate_code(self, code: str) -> bool:
        if not code.strip():
            return False
        return ":-" in code or "." in code

    def get_version(self) -> str:
        return "PythonDatalogBackend (regulog-core)"

    # -- DatalogEngine surface ------------------------------------------

    async def load_rules(self, rules: str) -> None:
        if not self.validate_code(rules):
            raise ValueError("Invalid Datalog syntax")
        self._rules_text = rules
        self._reset_backend()

    async def load_facts(self, facts: List[str]) -> None:
        self._facts_text = list(facts)
        self._reset_backend()

    async def query(self, query: str) -> bool:
        proof = await self.query_with_proof(query)
        return proof.result

    async def query_with_proof(self, query: str) -> DatalogProof:
        if self._rules_text is None:
            raise RuntimeError("No rules loaded. Call load_rules() first.")

        kernel_proof = self._run_backend()
        head = self._parse_head(query)
        target_predicate = head["predicate"]
        target_args = head["args"]

        # Match the query head against (facts ∪ derived_facts).
        all_facts = kernel_proof.facts | kernel_proof.derived_facts
        matched = False
        for fact in all_facts:
            if fact.predicate != target_predicate:
                continue
            if len(fact.args) != len(target_args):
                continue
            if all(
                a == "" or a[:1].isupper() or a == f_arg
                for a, f_arg in zip(target_args, fact.args)
            ):
                matched = True
                break

        derivation: List[DerivationStep] = []
        for idx, step in enumerate(kernel_proof.derivation_steps, start=1):
            derivation.append(
                DerivationStep(
                    step_number=idx,
                    conclusion=step.get("derived", ""),
                    rule_applied=step.get("rule"),
                    premises=[],
                    evaluation=str(step.get("substitution", {})),
                )
            )

        rules_used = self._extract_rule_heads()
        facts_used = list(self._facts_text)

        return DatalogProof(
            query=query,
            result=matched,
            derivation=derivation,
            facts_used=facts_used,
            rules_used=rules_used,
        )

    async def get_all_violations(self, violation_predicate: str) -> List[tuple]:
        if self._rules_text is None:
            raise RuntimeError("No rules loaded. Call load_rules() first.")
        proof = self._run_backend()
        out: List[tuple] = []
        for fact in proof.facts | proof.derived_facts:
            if fact.predicate == violation_predicate:
                out.append(tuple(fact.args))
        return out

    async def clear(self) -> None:
        self._rules_text = None
        self._facts_text = []
        self._backend = PythonDatalogBackend()

    # -- Internal helpers -----------------------------------------------

    def _reset_backend(self) -> None:
        """Rebuild the kernel backend from cached strings."""
        self._backend = PythonDatalogBackend()
        if self._rules_text:
            self._backend.parse(self._rules_text)
        for fact_line in self._facts_text:
            self._backend.parse(fact_line)

    def _run_backend(self) -> KernelDatalogProof:
        """Re-run the kernel to fixpoint and return the kernel-shaped proof."""
        # Re-parse on every run so repeated calls don't accumulate derived facts.
        self._reset_backend()
        return self._backend.run()

    @staticmethod
    def _parse_head(query: str) -> Dict[str, Any]:
        """Extract the predicate name and arg-list from a query string."""
        import re
        match = re.match(r"\s*(\w+)\s*\(([^)]*)\)\s*\.?\s*$", query)
        if not match:
            return {"predicate": query.strip(), "args": []}
        predicate = match.group(1)
        raw_args = match.group(2).split(",") if match.group(2).strip() else []
        args = [a.strip().strip('"').strip("'") for a in raw_args]
        return {"predicate": predicate, "args": args}

    def _extract_rule_heads(self) -> List[str]:
        """Return the head-predicate names of loaded rules, in declaration order."""
        if self._rules_text is None:
            return []
        names: List[str] = []
        for line in self._rules_text.split("\n"):
            stripped = line.strip()
            if ":-" in stripped:
                head = stripped.split(":-", 1)[0].strip()
                if "(" in head:
                    name = head.split("(", 1)[0].strip()
                    if name and name not in names:
                        names.append(name)
        return names


__all__ = [
    "SouffleDatalogEngine",
    "SquirrelAuditEngine",
    "PythonDatalogEngine",
]
