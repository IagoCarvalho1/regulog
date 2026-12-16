"""Soufflé Datalog engine implementation.

Wraps the external Soufflé compiler as a subprocess to execute Datalog
programs and emit a runtime-shaped
:class:`regulog_runtime.proof_extra.DatalogProof`.

Soufflé is verified at construction time; if the binary is missing the
constructor raises ``RuntimeError`` with installation instructions. There
is no Python dependency for Soufflé itself.
"""

from __future__ import annotations

import asyncio
import logging
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from regulog_runtime.interfaces import DatalogEngine
from regulog_runtime.proof_extra import DatalogProof, DerivationStep

try:
    import structlog
    logger = structlog.get_logger(__name__)
except ImportError:
    logger = logging.getLogger(__name__)


class SouffleDatalogEngine(DatalogEngine):
    """Soufflé-based Datalog execution engine.

    Compiles Datalog programs via the external ``souffle`` binary and
    extracts derivation traces for proofs. Provides the same async surface
    as every other :class:`DatalogEngine` so it can be swapped in by
    :class:`regulog_runtime.compliance_engine.ComplianceEngine` without
    callsite changes.
    """

    def __init__(
        self,
        souffle_path: Optional[str] = None,
        work_dir: Optional[Path] = None,
        enable_proof_tracking: bool = True,
    ):
        self.souffle_path = souffle_path or "souffle"
        self.work_dir = work_dir or Path(tempfile.gettempdir()) / "regulog_souffle"
        self.work_dir.mkdir(parents=True, exist_ok=True)

        self.enable_proof_tracking = enable_proof_tracking

        self.rules: Optional[str] = None
        self.facts: List[str] = []
        self.compiled_program: Optional[Path] = None

        self._verify_souffle_installation()

    def _verify_souffle_installation(self) -> None:
        """Verify Soufflé is installed and accessible."""
        try:
            result = subprocess.run(
                [self.souffle_path, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                logger.info(f"Soufflé engine initialized: {version}")
            else:
                raise RuntimeError("Soufflé binary found but returned error")
        except FileNotFoundError:
            raise RuntimeError(
                f"Soufflé not found at '{self.souffle_path}'. "
                f"Install with: sudo apt-get install souffle (Linux) "
                f"or brew install souffle (macOS)"
            )
        except Exception as e:
            raise RuntimeError(f"Failed to verify Soufflé installation: {e}")

    async def execute(self, code: str, context: Dict[str, Any]) -> Any:
        """Execute Datalog code (base interface implementation)."""
        await self.load_rules(code)
        if "facts" in context:
            await self.load_facts(context["facts"])
        if "query" in context:
            return await self.query(context["query"])
        return None

    def validate_code(self, code: str) -> bool:
        """Validate Datalog syntax (basic; full validation happens at compile time)."""
        if not code.strip():
            return False

        has_rules = ":-" in code
        has_facts = "." in code

        lines = [line.strip() for line in code.split("\n") if line.strip()]
        valid_lines = all(
            line.startswith("%") or
            line.startswith("//") or
            ":-" in line or
            line.endswith(".") or
            line.startswith(".") or
            line == ""
            for line in lines
        )

        return (has_rules or has_facts) and valid_lines

    def get_version(self) -> str:
        """Return Soufflé version string."""
        try:
            result = subprocess.run(
                [self.souffle_path, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.stdout.strip()
        except Exception:
            return "Soufflé (version unknown)"

    async def load_rules(self, rules: str) -> None:
        """Load Datalog rules; invalidates the compiled program cache."""
        if not self.validate_code(rules):
            raise ValueError("Invalid Datalog syntax")

        self.rules = rules
        self.compiled_program = None
        logger.debug(f"Loaded {len(rules)} characters of Datalog rules")

    async def load_facts(self, facts: List[str]) -> None:
        """Load the fact database."""
        self.facts = facts
        logger.debug(f"Loaded {len(facts)} facts")

    async def query(self, query: str) -> bool:
        """Execute a query, returning True if it succeeds."""
        proof = await self.query_with_proof(query)
        return proof.result

    async def query_with_proof(self, query: str) -> DatalogProof:
        """Execute a query and return a complete proof with derivation."""
        if not self.rules:
            raise RuntimeError("No rules loaded. Call load_rules() first.")

        program = self._build_program(query)
        program_file = self.work_dir / f"program_{id(self)}.dl"
        program_file.write_text(program)

        try:
            output = await self._execute_souffle(program_file)

            result = self._parse_query_result(output, query)
            derivation = (
                self._extract_derivation(output, query)
                if self.enable_proof_tracking
                else []
            )
            facts_used = self._extract_facts_used(derivation)
            rules_used = self._extract_rules_used(derivation)

            return DatalogProof(
                query=query,
                result=result,
                derivation=derivation,
                facts_used=facts_used,
                rules_used=rules_used,
            )

        except Exception as e:
            logger.error(f"Soufflé execution failed: {e}")
            raise RuntimeError(f"Failed to execute Datalog query: {e}")

        finally:
            if program_file.exists():
                program_file.unlink()

    async def get_all_violations(self, violation_predicate: str) -> List[tuple]:
        """Query for all instances of a violation predicate."""
        if not self.rules:
            raise RuntimeError("No rules loaded. Call load_rules() first.")

        program = self._build_program_for_relation(violation_predicate)
        program_file = self.work_dir / f"violations_{id(self)}.dl"
        program_file.write_text(program)

        try:
            output = await self._execute_souffle(program_file)
            violations = self._parse_relation_output(output, violation_predicate)
            return violations
        finally:
            if program_file.exists():
                program_file.unlink()

    async def clear(self) -> None:
        """Clear all loaded rules and facts."""
        self.rules = None
        self.facts = []
        self.compiled_program = None
        logger.debug("Cleared all rules and facts")

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_program(self, query: str) -> str:
        """Build a complete Datalog program with rules, facts, and a query directive."""
        program_parts = []

        if self.rules:
            program_parts.append("// Rules")
            program_parts.append(self.rules)
            program_parts.append("")

        if self.facts:
            program_parts.append("// Facts")
            for fact in self.facts:
                if not fact.strip().endswith("."):
                    fact = fact + "."
                program_parts.append(fact)
            program_parts.append("")

        program_parts.append(f"// Query: {query}")
        program_parts.append(".decl query_result()")
        program_parts.append(f"query_result() :- {query}.")
        program_parts.append(".output query_result(IO=stdout)")

        return "\n".join(program_parts)

    def _build_program_for_relation(self, relation_name: str) -> str:
        """Build a program that outputs all tuples in the named relation."""
        program_parts = []

        if self.rules:
            program_parts.append(self.rules)
            program_parts.append("")

        if self.facts:
            for fact in self.facts:
                if not fact.strip().endswith("."):
                    fact = fact + "."
                program_parts.append(fact)
            program_parts.append("")

        program_parts.append(f".output {relation_name}(IO=stdout)")
        return "\n".join(program_parts)

    async def _execute_souffle(self, program_file: Path) -> str:
        """Run Soufflé on a program file and return stdout."""
        cmd = [
            self.souffle_path,
            str(program_file),
            "-D-",
        ]

        if self.enable_proof_tracking:
            cmd.append("--explain=provenance")

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(self.work_dir),
        )

        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            error_msg = stderr.decode() if stderr else "Unknown error"
            raise RuntimeError(f"Soufflé compilation/execution failed: {error_msg}")

        return stdout.decode()

    def _extract_predicate_name(self, query: str) -> str:
        """Extract the leading predicate name from a query string."""
        match = re.match(r"(\w+)\s*\(", query)
        if match:
            return match.group(1)
        return "unknown"

    def _parse_query_result(self, output: str, query: str) -> bool:
        """Parse Soufflé output to determine whether the query succeeded."""
        return "query_result" in output or "query_result()" in output

    def _parse_relation_output(self, output: str, relation_name: str) -> List[tuple]:
        """Parse Soufflé output for tuples in the named relation."""
        violations = []

        for line in output.split("\n"):
            line = line.strip()
            if not line or line.startswith("//"):
                continue

            if line.startswith(relation_name + "("):
                args_str = line[len(relation_name) + 1:-1]
                args = [arg.strip().strip('"') for arg in args_str.split(",")]
                violations.append(tuple(args))

        return violations

    def _extract_derivation(self, output: str, query: str) -> List[DerivationStep]:
        """Extract derivation steps from Soufflé provenance output.

        This is a placeholder. Full provenance extraction requires parsing
        Soufflé's ``--explain`` output, which is queued for a follow-up.
        """
        derivation: List[DerivationStep] = []
        derivation.append(
            DerivationStep(
                step_number=1,
                conclusion=query,
                rule_applied="direct_evaluation",
                premises=[],
                evaluation="Query evaluated by Soufflé engine",
            )
        )
        return derivation

    def _extract_facts_used(self, derivation: List[DerivationStep]) -> List[str]:
        """Return the (truncated) list of facts used; placeholder pending real provenance."""
        return self.facts[:10]

    def _extract_rules_used(self, derivation: List[DerivationStep]) -> List[str]:
        """Return rule head-predicate names mentioned in the loaded rules."""
        if not self.rules:
            return []

        rule_names: List[str] = []
        for line in self.rules.split("\n"):
            if ":-" in line:
                head = line.split(":-")[0].strip()
                if "(" in head:
                    name = head.split("(")[0].strip()
                    if name and name not in rule_names:
                        rule_names.append(name)

        return rule_names


__all__ = ["SouffleDatalogEngine"]
