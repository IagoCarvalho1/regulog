"""Unit tests for the Soufflé Datalog engine.

Imports rewritten for the new ``regulog-runtime`` layout — the legacy
``regulog.engines`` / ``regulog.runtime.proof`` paths are gone.
"""

from __future__ import annotations

import subprocess
from unittest.mock import AsyncMock, Mock, patch

import pytest

from regulog_runtime.engines import SouffleDatalogEngine
from regulog_runtime.proof_extra import DatalogProof, DerivationStep


@pytest.fixture
def mock_souffle_available():
    """Mock Soufflé being available."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = Mock(
            returncode=0,
            stdout="Soufflé 2.4.1\n",
        )
        yield mock_run


class TestSouffleEngineBasics:
    """Basic engine functionality."""

    def test_initialization(self, mock_souffle_available):
        engine = SouffleDatalogEngine()

        assert engine.souffle_path == "souffle"
        assert engine.work_dir.exists()
        assert engine.enable_proof_tracking is True
        assert engine.rules is None
        assert engine.facts == []

    def test_initialization_missing_souffle(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            with pytest.raises(RuntimeError, match="Soufflé not found"):
                SouffleDatalogEngine()

    def test_get_version(self, mock_souffle_available):
        engine = SouffleDatalogEngine()
        version = engine.get_version()
        assert "Soufflé" in version

    def test_validate_code_valid(self, mock_souffle_available):
        engine = SouffleDatalogEngine()

        valid_code = """
            parent("Alice", "Bob").
            ancestor(X, Y) :- parent(X, Y).
        """

        assert engine.validate_code(valid_code) is True

    def test_validate_code_invalid(self, mock_souffle_available):
        engine = SouffleDatalogEngine()

        assert engine.validate_code("") is False
        assert engine.validate_code("   ") is False


class TestRuleAndFactLoading:
    """Rule and fact loading."""

    @pytest.fixture
    def engine(self, mock_souffle_available):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Soufflé 2.4.1\n")
            return SouffleDatalogEngine()

    @pytest.mark.asyncio
    async def test_load_rules(self, engine):
        rules = """
            parent("Alice", "Bob").
            ancestor(X, Y) :- parent(X, Y).
        """

        await engine.load_rules(rules)
        assert engine.rules == rules

    @pytest.mark.asyncio
    async def test_load_rules_invalid(self, engine):
        with pytest.raises(ValueError, match="Invalid Datalog syntax"):
            await engine.load_rules("")

    @pytest.mark.asyncio
    async def test_load_facts(self, engine):
        facts = [
            'client_knowledge_score("CLIENT_001", "crypto", 2).',
            'client_liquid_assets("CLIENT_001", 65000).',
        ]

        await engine.load_facts(facts)
        assert engine.facts == facts
        assert len(engine.facts) == 2

    @pytest.mark.asyncio
    async def test_clear(self, engine):
        await engine.load_rules('parent("A", "B").')
        await engine.load_facts(["fact1.", "fact2."])

        await engine.clear()

        assert engine.rules is None
        assert engine.facts == []


class TestQueryExecution:
    """Query execution with mocked Soufflé."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Soufflé 2.4.1\n")
            return SouffleDatalogEngine()

    @pytest.mark.asyncio
    async def test_query_success(self, engine):
        rules = 'parent("Alice", "Bob").'
        await engine.load_rules(rules)

        with patch.object(engine, "_execute_souffle", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = "query_result()\n"

            result = await engine.query('parent("Alice", "Bob")')

            assert result is True
            mock_exec.assert_called_once()

    @pytest.mark.asyncio
    async def test_query_failure(self, engine):
        rules = 'parent("Alice", "Bob").'
        await engine.load_rules(rules)

        with patch.object(engine, "_execute_souffle", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = ""

            result = await engine.query('parent("Alice", "Charlie")')
            assert result is False

    @pytest.mark.asyncio
    async def test_query_without_rules(self, engine):
        with pytest.raises(RuntimeError, match="No rules loaded"):
            await engine.query('parent("Alice", "Bob")')


class TestProofGeneration:
    """Proof generation."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Soufflé 2.4.1\n")
            return SouffleDatalogEngine()

    @pytest.mark.asyncio
    async def test_query_with_proof_success(self, engine):
        rules = """
            parent("Alice", "Bob").
            ancestor(X, Y) :- parent(X, Y).
        """
        await engine.load_rules(rules)

        with patch.object(engine, "_execute_souffle", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = "query_result()\nancestor(Alice, Bob)\n"

            proof = await engine.query_with_proof('ancestor("Alice", "Bob")')

            assert isinstance(proof, DatalogProof)
            assert proof.query == 'ancestor("Alice", "Bob")'
            assert proof.result is True
            assert len(proof.derivation) > 0

    @pytest.mark.asyncio
    async def test_query_with_proof_failure(self, engine):
        rules = 'parent("Alice", "Bob").'
        await engine.load_rules(rules)

        with patch.object(engine, "_execute_souffle", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = ""

            proof = await engine.query_with_proof('parent("Alice", "Charlie")')
            assert proof.result is False

    @pytest.mark.asyncio
    async def test_proof_contains_facts_and_rules(self, engine):
        rules = """
            suitable(X) :- knowledge(X, Score), Score > 3.
        """
        facts = ['knowledge("CLIENT_001", 4).']

        await engine.load_rules(rules)
        await engine.load_facts(facts)

        with patch.object(engine, "_execute_souffle", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = "query_result()\nsuitable(CLIENT_001)\n"

            proof = await engine.query_with_proof('suitable("CLIENT_001")')

            assert len(proof.facts_used) > 0
            assert len(proof.rules_used) > 0


class TestViolationQuerying:
    """Querying for violations."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Soufflé 2.4.1\n")
            return SouffleDatalogEngine()

    @pytest.mark.asyncio
    async def test_get_all_violations(self, engine):
        rules = """
            fca_violation("C1", "knowledge", "crypto").
            fca_violation("C1", "risk", "crypto").
        """
        await engine.load_rules(rules)

        with patch.object(engine, "_execute_souffle", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = """
fca_violation("C1", "knowledge", "crypto")
fca_violation("C1", "risk", "crypto")
            """

            violations = await engine.get_all_violations("fca_violation")

            assert len(violations) == 2
            assert ("C1", "knowledge", "crypto") in violations
            assert ("C1", "risk", "crypto") in violations


class TestErrorHandling:
    """Error handling."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Soufflé 2.4.1\n")
            return SouffleDatalogEngine()

    @pytest.mark.asyncio
    async def test_souffle_compilation_error(self, engine):
        await engine.load_rules('parent("Alice", "Bob").')

        with patch.object(engine, "_execute_souffle", new_callable=AsyncMock) as mock_exec:
            mock_exec.side_effect = RuntimeError("Compilation failed: syntax error")

            with pytest.raises(RuntimeError, match="Failed to execute Datalog query"):
                await engine.query_with_proof('parent("Alice", "Bob")')


class TestProgramBuilding:
    """Internal program building."""

    @pytest.fixture
    def engine(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Soufflé 2.4.1\n")
            return SouffleDatalogEngine()

    @pytest.mark.asyncio
    async def test_build_program(self, engine):
        rules = "ancestor(X, Y) :- parent(X, Y)."
        facts = ['parent("Alice", "Bob").']

        await engine.load_rules(rules)
        await engine.load_facts(facts)

        program = engine._build_program('ancestor("Alice", "Bob")')

        assert "ancestor(X, Y) :- parent(X, Y)" in program
        assert 'parent("Alice", "Bob")' in program
        assert "query_result()" in program

    def test_extract_predicate_name(self, engine):
        assert engine._extract_predicate_name('parent("A", "B")') == "parent"
        assert engine._extract_predicate_name('ancestor("A", "B")') == "ancestor"
        assert (
            engine._extract_predicate_name('can_recommend("F", "C", "P", 100)')
            == "can_recommend"
        )


# Integration tests (only run if Soufflé is installed)


@pytest.mark.integration
@pytest.mark.skipif(
    subprocess.run(["which", "souffle"], capture_output=True).returncode != 0,
    reason="Soufflé not installed",
)
class TestSouffleIntegration:
    """Integration tests with real Soufflé."""

    @pytest.mark.asyncio
    async def test_real_souffle_simple_query(self):
        engine = SouffleDatalogEngine()

        rules = """
            parent("Alice", "Bob").
            parent("Bob", "Charlie").
            ancestor(X, Y) :- parent(X, Y).
            ancestor(X, Y) :- parent(X, Z), ancestor(Z, Y).
        """

        await engine.load_rules(rules)
        proof = await engine.query_with_proof('ancestor("Alice", "Charlie")')

        assert proof.result is True
        assert proof.query == 'ancestor("Alice", "Charlie")'

    @pytest.mark.asyncio
    async def test_real_souffle_with_facts(self):
        engine = SouffleDatalogEngine()

        rules = """
            suitable(Client) :- knowledge(Client, Score), Score >= 4.
        """
        facts = [
            'knowledge("CLIENT_001", 5).',
            'knowledge("CLIENT_002", 2).',
        ]

        await engine.load_rules(rules)
        await engine.load_facts(facts)

        proof1 = await engine.query_with_proof('suitable("CLIENT_001")')
        assert proof1.result is True

        proof2 = await engine.query_with_proof('suitable("CLIENT_002")')
        assert proof2.result is False
