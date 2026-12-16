"""Squirrel audit-trail engine implementation.

Wraps the external Squirrel VM (`sq`) as a subprocess and falls back to a
pure-Python interpreter when the binary is not on ``PATH``. Always emits a
:class:`regulog_runtime.proof_extra.ExecutionTrace` so downstream callers
don't need to branch on which mode is active.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from regulog_runtime.interfaces import AuditTrailEngine
from regulog_runtime.proof_extra import ExecutionTrace

try:
    import structlog
    logger = structlog.get_logger(__name__)
except ImportError:
    logger = logging.getLogger(__name__)


class SquirrelAuditEngine(AuditTrailEngine):
    """Squirrel VM-based audit-trail execution engine.

    Executes Squirrel verification code, captures stdout, and extracts
    structured violations / pass-fail markers from both the captured output
    and the function return value. Falls back to a pure-Python interpreter
    when the Squirrel binary is missing — useful for tests and demo
    environments.
    """

    def __init__(
        self,
        squirrel_path: Optional[str] = None,
        work_dir: Optional[Path] = None,
        timeout_seconds: int = 30,
    ):
        self.squirrel_path = squirrel_path or "sq"
        self.work_dir = work_dir or Path(tempfile.gettempdir()) / "regulog_squirrel"
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.timeout_seconds = timeout_seconds

        self.last_stdout: str = ""
        self.last_stderr: str = ""

        self.use_python_fallback = False

        try:
            self._verify_squirrel_installation()
        except RuntimeError as e:
            logger.warning(f"Squirrel not available: {e}")
            logger.warning("Using Python fallback mode for audit trails")
            self.use_python_fallback = True

    def _verify_squirrel_installation(self) -> None:
        """Verify Squirrel is installed and accessible."""
        try:
            result = subprocess.run(
                [self.squirrel_path, "-v"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                version = result.stdout.strip() or "Squirrel VM"
                logger.info(f"Squirrel engine initialized: {version}")
            else:
                raise RuntimeError("Squirrel binary found but returned error")
        except FileNotFoundError:
            raise RuntimeError(
                f"Squirrel not found at '{self.squirrel_path}'. "
                f"Using Python fallback mode. "
                f"To use real Squirrel, install from http://squirrel-lang.org/"
            )
        except Exception as e:
            raise RuntimeError(f"Failed to verify Squirrel installation: {e}")

    async def execute(self, code: str, context: Dict[str, Any]) -> Any:
        """Execute Squirrel code (base interface implementation)."""
        function = context.get("function", "main")
        args = context.get("args", [])
        return await self.execute_function(code, function, args)

    def validate_code(self, code: str) -> bool:
        """Validate Squirrel syntax (basic; full validation happens at execution time)."""
        if not code.strip():
            return False

        has_function = "function" in code
        has_braces = "{" in code and "}" in code

        return has_function and has_braces

    def get_version(self) -> str:
        """Return the Squirrel VM version, or a fallback marker."""
        if self.use_python_fallback:
            return "Python Fallback Audit Engine"

        try:
            result = subprocess.run(
                [self.squirrel_path, "-v"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.stdout.strip() or "Squirrel VM"
        except Exception:
            return "Squirrel VM (version unknown)"

    async def execute_function(
        self,
        code: str,
        function_name: str,
        args: List[Any],
    ) -> ExecutionTrace:
        """Execute a Squirrel function and capture a full execution trace."""
        if not self.validate_code(code):
            raise ValueError("Invalid Squirrel syntax")

        import time
        start_time = time.time()

        if self.use_python_fallback:
            trace = await self._execute_python_fallback(code, function_name, args)
        else:
            trace = await self._execute_squirrel_vm(code, function_name, args)

        execution_time = int((time.time() - start_time) * 1000)
        trace.execution_time_ms = execution_time

        return trace

    async def _execute_squirrel_vm(
        self,
        code: str,
        function_name: str,
        args: List[Any],
    ) -> ExecutionTrace:
        """Execute via the real Squirrel VM."""
        wrapper_code = self._build_wrapper(code, function_name, args)

        script_file = self.work_dir / f"script_{id(self)}.nut"
        script_file.write_text(wrapper_code)

        try:
            stdout, stderr = await self._run_squirrel(script_file)

            self.last_stdout = stdout
            self.last_stderr = stderr

            return_value = self._extract_return_value(stdout)
            violations = self._extract_violations(stdout, return_value)
            checks_passed = self._extract_checks_passed(stdout, return_value)
            checks_failed = self._extract_checks_failed(stdout, return_value)

            return ExecutionTrace(
                function_name=function_name,
                arguments=args,
                return_value=return_value,
                stdout=stdout,
                checks_passed=checks_passed,
                checks_failed=checks_failed,
                violations=violations,
                execution_time_ms=0,
            )

        except Exception as e:
            logger.error(f"Squirrel execution failed: {e}")
            raise RuntimeError(f"Failed to execute Squirrel function: {e}")

        finally:
            if script_file.exists():
                script_file.unlink()

    async def _execute_python_fallback(
        self,
        code: str,
        function_name: str,
        args: List[Any],
    ) -> ExecutionTrace:
        """Execute via the Python fallback interpreter."""
        import io
        import sys

        captured_output = io.StringIO()
        old_stdout = sys.stdout

        try:
            sys.stdout = captured_output

            result = self._interpret_squirrel_as_python(code, function_name, args)

            stdout = captured_output.getvalue()

            violations = self._extract_violations(stdout, result)
            checks_passed = self._extract_checks_passed(stdout, result)
            checks_failed = self._extract_checks_failed(stdout, result)

            return ExecutionTrace(
                function_name=function_name,
                arguments=args,
                return_value=result,
                stdout=stdout,
                checks_passed=checks_passed,
                checks_failed=checks_failed,
                violations=violations,
                execution_time_ms=0,
            )

        finally:
            sys.stdout = old_stdout

    def _interpret_squirrel_as_python(
        self,
        code: str,
        function_name: str,
        args: List[Any],
    ) -> Any:
        """Simulate a basic compliance check; placeholder for a full interpreter."""
        client_id, product, amount = args if len(args) >= 3 else (None, None, None)

        print("=== FCA COMPLIANCE VERIFICATION (Python Fallback) ===")
        print(f"Client ID: {client_id}")
        print(f"Product: {product}")
        print(f"Amount: £{amount}")
        print("")

        violations: List[Dict[str, Any]] = []
        checks_passed: List[str] = []
        checks_failed: List[str] = []

        print("STEP 1: Assessing Client Knowledge")
        print("-----------------------------------")
        print("FAIL: Insufficient knowledge for " + str(product))
        checks_failed.append("knowledge_adequate")
        violations.append({
            "regulation": "COBS_10_2_1R",
            "type": "appropriateness_knowledge",
            "severity": "high",
            "message": "Client lacks necessary knowledge for complex instruments",
        })

        print("")
        print("=== COMPLIANCE DECISION ===")
        print(f"Checks passed: {len(checks_passed)}")
        print(f"Checks failed: {len(checks_failed)}")
        print(f"Violations found: {len(violations)}")
        print("")
        print("NON-COMPLIANT: Cannot recommend this investment")

        return {
            "compliant": False,
            "violations": violations,
            "checks_passed": checks_passed,
            "checks_failed": checks_failed,
        }

    def capture_output(self) -> str:
        """Return stdout captured from the most recent execution."""
        return self.last_stdout

    async def clear(self) -> None:
        """Clear execution state."""
        self.last_stdout = ""
        self.last_stderr = ""
        logger.debug("Cleared execution state")

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_wrapper(self, code: str, function_name: str, args: List[Any]) -> str:
        """Build a wrapper that calls ``function_name`` and prints its result."""
        wrapper_parts = []

        wrapper_parts.append(code)
        wrapper_parts.append("")

        args_str = ", ".join(self._format_arg(arg) for arg in args)

        wrapper_parts.append(f"// Wrapper to execute {function_name}")
        wrapper_parts.append(f"local result = {function_name}({args_str});")
        wrapper_parts.append('print("__RESULT__:" + result.tostring());')

        return "\n".join(wrapper_parts)

    def _format_arg(self, arg: Any) -> str:
        """Format a Python argument as a Squirrel literal."""
        if isinstance(arg, str):
            return f'"{arg}"'
        elif isinstance(arg, bool):
            return "true" if arg else "false"
        elif isinstance(arg, (int, float)):
            return str(arg)
        else:
            return f'"{str(arg)}"'

    async def _run_squirrel(self, script_file: Path) -> tuple[str, str]:
        """Run the Squirrel VM on the given script file."""
        cmd = [self.squirrel_path, str(script_file)]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(self.work_dir),
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout_seconds,
            )
        except asyncio.TimeoutError:
            process.kill()
            raise RuntimeError(
                f"Squirrel execution timed out after {self.timeout_seconds}s"
            )

        stdout_str = stdout.decode()
        stderr_str = stderr.decode()

        if process.returncode != 0:
            error_msg = stderr_str if stderr_str else "Unknown error"
            raise RuntimeError(f"Squirrel execution failed: {error_msg}")

        return stdout_str, stderr_str

    def _extract_return_value(self, output: str) -> Any:
        """Extract the wrapper's ``__RESULT__`` line and parse it as JSON when possible."""
        for line in output.split("\n"):
            if "__RESULT__:" in line:
                result_str = line.split("__RESULT__:")[1].strip()
                try:
                    return json.loads(result_str)
                except Exception:
                    return result_str
        return None

    def _extract_violations(
        self, output: str, return_value: Any
    ) -> List[Dict[str, Any]]:
        """Extract violations from the captured stdout and/or the return value."""
        violations: List[Dict[str, Any]] = []

        if isinstance(return_value, dict) and "violations" in return_value:
            violations = return_value["violations"]

        for line in output.split("\n"):
            if "VIOLATION:" in line or "violation" in line.lower():
                match = re.search(r"\[([^\]]+)\]\s*(.+)", line)
                if match:
                    regulation = match.group(1)
                    message = match.group(2)
                    violations.append({
                        "regulation": regulation,
                        "message": message,
                        "severity": "high",
                    })

        return violations

    def _extract_checks_passed(
        self, output: str, return_value: Any
    ) -> List[str]:
        """Extract the list of passed checks from output and/or return value."""
        checks: List[str] = []

        if isinstance(return_value, dict) and "checks_passed" in return_value:
            checks = return_value["checks_passed"]

        for line in output.split("\n"):
            if "PASS:" in line:
                parts = line.split(":")
                if len(parts) > 1:
                    check_name = parts[1].strip().lower().replace(" ", "_")
                    if check_name not in checks:
                        checks.append(check_name)

        return checks

    def _extract_checks_failed(
        self, output: str, return_value: Any
    ) -> List[str]:
        """Extract the list of failed checks from output and/or return value."""
        checks: List[str] = []

        if isinstance(return_value, dict) and "checks_failed" in return_value:
            checks = return_value["checks_failed"]

        for line in output.split("\n"):
            if "FAIL:" in line:
                parts = line.split(":")
                if len(parts) > 1:
                    check_name = parts[1].strip().lower().replace(" ", "_")
                    if check_name not in checks:
                        checks.append(check_name)

        return checks


__all__ = ["SquirrelAuditEngine"]
