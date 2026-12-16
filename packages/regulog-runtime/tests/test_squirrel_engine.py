"""Unit tests for the Squirrel audit-trail engine.

Imports rewritten for the new ``regulog-runtime`` layout. The Squirrel
engine includes a Python fallback so most tests run unchanged when the
``sq`` binary is unavailable.
"""

from __future__ import annotations

import subprocess
from unittest.mock import Mock, patch

import pytest

from regulog_runtime.engines import SquirrelAuditEngine
from regulog_runtime.proof_extra import ExecutionTrace


class TestSquirrelEngineBasics:
    """Basic engine functionality."""

    def test_initialization_fallback_mode(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            engine = SquirrelAuditEngine()

            assert engine.use_python_fallback is True
            assert engine.work_dir.exists()

    def test_initialization_with_squirrel(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Squirrel 3.1\n")

            engine = SquirrelAuditEngine()

            assert engine.use_python_fallback is False
            assert engine.squirrel_path == "sq"

    def test_get_version_fallback(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            engine = SquirrelAuditEngine()
            version = engine.get_version()

            assert "Python Fallback" in version

    def test_validate_code_valid(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            engine = SquirrelAuditEngine()

            valid_code = """
                function verify_compliance(client_id) {
                    print("Checking compliance");
                    return {compliant: true};
                }
            """

            assert engine.validate_code(valid_code) is True

    def test_validate_code_invalid(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            engine = SquirrelAuditEngine()

            assert engine.validate_code("") is False
            assert engine.validate_code("   ") is False
            assert engine.validate_code("no function here") is False


class TestPythonFallbackExecution:
    """Python fallback execution."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            return SquirrelAuditEngine()

    @pytest.mark.asyncio
    async def test_execute_function_basic(self, engine):
        code = """
            function verify_compliance(client_id, product, amount) {
                print("=== Compliance Check ===");
                return {compliant: true};
            }
        """

        trace = await engine.execute_function(
            code=code,
            function_name="verify_compliance",
            args=["CLIENT_001", "cryptocurrency", 50000],
        )

        assert isinstance(trace, ExecutionTrace)
        assert trace.function_name == "verify_compliance"
        assert trace.arguments == ["CLIENT_001", "cryptocurrency", 50000]
        assert len(trace.stdout) > 0

    @pytest.mark.asyncio
    async def test_execute_function_captures_stdout(self, engine):
        code = """
            function test_func(msg) {
                print("Test message");
                return {result: "ok"};
            }
        """

        trace = await engine.execute_function(
            code=code,
            function_name="test_func",
            args=["hello"],
        )

        assert "FCA COMPLIANCE VERIFICATION" in trace.stdout
        assert len(trace.stdout) > 0

    @pytest.mark.asyncio
    async def test_execute_function_extracts_violations(self, engine):
        code = """
            function check_compliance(client_id) {
                return {
                    compliant: false,
                    violations: [
                        {regulation: "COBS_9_2_1R", message: "Test violation"}
                    ]
                };
            }
        """

        trace = await engine.execute_function(
            code=code,
            function_name="check_compliance",
            args=["CLIENT_001"],
        )

        assert len(trace.violations) > 0

    @pytest.mark.asyncio
    async def test_execute_function_measures_time(self, engine):
        code = """
            function quick_check() {
                return {compliant: true};
            }
        """

        trace = await engine.execute_function(
            code=code,
            function_name="quick_check",
            args=[],
        )

        assert trace.execution_time_ms >= 0

    @pytest.mark.asyncio
    async def test_execute_function_invalid_code(self, engine):
        with pytest.raises(ValueError, match="Invalid Squirrel syntax"):
            await engine.execute_function(
                code="",
                function_name="test",
                args=[],
            )


class TestOutputParsing:
    """Output parsing."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            return SquirrelAuditEngine()

    def test_extract_violations_from_output(self, engine):
        output = """
        STEP 1: Check
        FAIL: Knowledge check
        VIOLATION: [COBS_10_2_1R] Insufficient knowledge
        """

        result = {"violations": []}
        violations = engine._extract_violations(output, result)

        assert len(violations) > 0

    def test_extract_checks_passed_from_output(self, engine):
        output = """
        PASS: Financial suitability
        PASS: Risk tolerance
        """

        result: dict = {}
        checks = engine._extract_checks_passed(output, result)

        assert "financial_suitability" in checks
        assert "risk_tolerance" in checks

    def test_extract_checks_failed_from_output(self, engine):
        output = """
        FAIL: Knowledge adequate
        FAIL: Experience sufficient
        """

        result: dict = {}
        checks = engine._extract_checks_failed(output, result)

        assert "knowledge_adequate" in checks
        assert "experience_sufficient" in checks

    def test_extract_from_return_value(self, engine):
        return_value = {
            "compliant": False,
            "violations": [
                {"regulation": "COBS_9_2_1R", "message": "Test"}
            ],
            "checks_passed": ["check1"],
            "checks_failed": ["check2"],
        }

        violations = engine._extract_violations("", return_value)
        passed = engine._extract_checks_passed("", return_value)
        failed = engine._extract_checks_failed("", return_value)

        assert len(violations) == 1
        assert "check1" in passed
        assert "check2" in failed


class TestExecutionTrace:
    """ExecutionTrace creation and formatting."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            return SquirrelAuditEngine()

    @pytest.mark.asyncio
    async def test_trace_contains_all_fields(self, engine):
        code = "function test() { return {compliant: true}; }"

        trace = await engine.execute_function(
            code=code,
            function_name="test",
            args=[],
        )

        assert hasattr(trace, "function_name")
        assert hasattr(trace, "arguments")
        assert hasattr(trace, "return_value")
        assert hasattr(trace, "stdout")
        assert hasattr(trace, "checks_passed")
        assert hasattr(trace, "checks_failed")
        assert hasattr(trace, "violations")
        assert hasattr(trace, "execution_time_ms")

    @pytest.mark.asyncio
    async def test_trace_to_audit_format(self, engine):
        code = "function test() { return {compliant: false}; }"

        trace = await engine.execute_function(
            code=code,
            function_name="test",
            args=["arg1"],
        )

        audit = trace.to_audit_format()

        assert audit["proof_type"] == "business_execution_trace"
        assert audit["function"] == "test"
        assert audit["human_readable"] is True
        assert "execution_log" in audit


class TestClearState:
    """State clearing."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            return SquirrelAuditEngine()

    @pytest.mark.asyncio
    async def test_clear_state(self, engine):
        code = "function test() { print('test'); return {}; }"
        await engine.execute_function(code, "test", [])

        await engine.clear()

        assert engine.last_stdout == ""
        assert engine.last_stderr == ""

    def test_capture_output(self, engine):
        engine.last_stdout = "Test output"
        captured = engine.capture_output()
        assert captured == "Test output"


class TestSquirrelVMExecution:
    """Tests that target the real-VM code path with mocks."""

    @pytest.fixture
    def mock_squirrel_available(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Squirrel 3.1\n")
            yield mock_run

    @pytest.mark.asyncio
    async def test_build_wrapper(self, mock_squirrel_available):
        engine = SquirrelAuditEngine()

        code = "function test(x) { return x; }"
        wrapper = engine._build_wrapper(code, "test", [42])

        assert "function test(x)" in wrapper
        assert "local result = test(42)" in wrapper
        assert "__RESULT__" in wrapper

    @pytest.mark.asyncio
    async def test_format_arg_types(self, mock_squirrel_available):
        engine = SquirrelAuditEngine()

        assert engine._format_arg("string") == '"string"'
        assert engine._format_arg(42) == "42"
        assert engine._format_arg(3.14) == "3.14"
        assert engine._format_arg(True) == "true"
        assert engine._format_arg(False) == "false"

    @pytest.mark.asyncio
    async def test_extract_return_value_json(self, mock_squirrel_available):
        engine = SquirrelAuditEngine()

        output = '__RESULT__:{"compliant": true, "count": 5}'
        result = engine._extract_return_value(output)

        assert isinstance(result, dict)
        assert result["compliant"] is True
        assert result["count"] == 5


# Integration tests (only run if Squirrel VM is installed)


@pytest.mark.integration
@pytest.mark.skipif(
    subprocess.run(["which", "sq"], capture_output=True).returncode != 0,
    reason="Squirrel VM not installed",
)
class TestSquirrelIntegration:
    """Integration tests with real Squirrel VM."""

    @pytest.mark.asyncio
    async def test_real_squirrel_simple_function(self):
        engine = SquirrelAuditEngine()

        code = """
            function greet(name) {
                print("Hello, " + name);
                return {message: "greeted", name: name};
            }
        """

        trace = await engine.execute_function(
            code=code,
            function_name="greet",
            args=["Alice"],
        )

        assert "Hello, Alice" in trace.stdout
        assert trace.function_name == "greet"
