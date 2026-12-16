"""Smoke test for the LLM proof-generator surface (no real LLM)."""

from __future__ import annotations

import pytest

from regulog_runtime.generated_code import (
    GeneratedComplianceProof,
    GeneratedDatalogCode,
    GeneratedSquirrelCode,
)
from regulog_runtime.proof_generator import (
    LLMProofGenerator,
    ProofGenerationContext,
)


def test_proof_generation_context_helpers() -> None:
    ctx = ProofGenerationContext(
        scenario={"product": "crypto", "amount": 50000},
        regulations=[
            {"id": "COBS_9_2_1R", "text": "Suitability rule"},
            {"id": "COBS_10_2_1R", "text": "Appropriateness rule"},
        ],
        client_profile={"client_id": "C1"},
    )

    assert ctx.get_regulation_ids() == ["COBS_9_2_1R", "COBS_10_2_1R"]
    assert ctx.get_regulation_texts() == ["Suitability rule", "Appropriateness rule"]
    prompt_dict = ctx.to_prompt_dict()
    assert prompt_dict["scenario"]["product"] == "crypto"
    assert prompt_dict["additional_context"] == {}


def test_llm_proof_generator_is_abstract() -> None:
    with pytest.raises(TypeError):
        LLMProofGenerator()  # type: ignore[abstract]


@pytest.mark.asyncio
async def test_concrete_subclass_generate() -> None:
    """A mock concrete generator can satisfy the ABC and return a proof."""

    class StubGenerator(LLMProofGenerator):
        def __init__(self) -> None:
            self.last_context: ProofGenerationContext | None = None

        async def generate_proof(
            self, context: ProofGenerationContext
        ) -> GeneratedComplianceProof:
            self.last_context = context
            return GeneratedComplianceProof(
                datalog_code=GeneratedDatalogCode(
                    rules='violation(X) :- bad(X).\nbad("c1").',
                    entry_query='violation("c1")',
                    violation_predicates=["violation"],
                ),
                squirrel_code=GeneratedSquirrelCode(
                    code=(
                        'function verify_compliance(client_id, product, amount) {\n'
                        '    return {compliant: false};\n'
                        '}'
                    ),
                    entry_function="verify_compliance",
                    required_args=["client_id", "product", "amount"],
                ),
                llm_model="stub",
            )

        async def validate_generation(self, proof: GeneratedComplianceProof) -> bool:
            return proof.validate()

        def get_model_info(self):
            return {"provider": "stub", "model": "stub", "temperature": "0.0"}

        def get_token_usage(self):
            return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    gen = StubGenerator()
    ctx = ProofGenerationContext(
        scenario={"product": "test", "amount": 1000},
        regulations=[],
        client_profile={"client_id": "c1"},
    )

    proof = await gen.generate_proof(ctx)
    assert isinstance(proof, GeneratedComplianceProof)
    assert proof.validate() is True
    assert await gen.validate_generation(proof) is True
    assert gen.get_model_info()["provider"] == "stub"
    assert gen.last_context is ctx


@pytest.mark.asyncio
async def test_generated_proof_executes_with_engines() -> None:
    """Round-trip: stub generator → adapter Datalog engine → CombinedProof.

    ``CombinedProof.is_consistent`` requires
    ``datalog_proof.result == (no_violations)``. The convention is that the
    entry query represents *compliance* (e.g. ``can_recommend(...)``) — so
    a True datalog result must align with an empty violations list, and a
    False result must align with at least one violation.
    """
    from regulog_runtime.engines import PythonDatalogEngine
    from regulog_runtime.interfaces import AuditTrailEngine
    from regulog_runtime.proof_extra import CombinedProof, ExecutionTrace

    class StubAuditEngine(AuditTrailEngine):
        async def execute(self, code, context):
            return None

        def validate_code(self, code: str) -> bool:
            return True

        def get_version(self) -> str:
            return "stub-audit"

        async def execute_function(self, code, function_name, args):
            # No violations → must agree with a True datalog result.
            return ExecutionTrace(
                function_name=function_name,
                arguments=args,
                return_value={"compliant": True},
                violations=[],
            )

        def capture_output(self) -> str:
            return ""

        async def clear(self) -> None:
            return None

    # A simple program where the entry query unifies — datalog result True.
    proof = GeneratedComplianceProof(
        datalog_code=GeneratedDatalogCode(
            rules='compliant_client("c1").',
            entry_query='compliant_client("c1")',
            violation_predicates=[],
        ),
        squirrel_code=GeneratedSquirrelCode(
            code=(
                'function verify_compliance(client_id, product, amount) {\n'
                '    return {compliant: true};\n'
                '}'
            ),
            entry_function="verify_compliance",
            required_args=["client_id", "product", "amount"],
        ),
        llm_model="stub",
    )

    datalog = PythonDatalogEngine()
    audit = StubAuditEngine()

    combined = await proof.execute_with_engines(
        datalog_engine=datalog,
        audit_engine=audit,
        facts=[],
        squirrel_args=["c1", "crypto", 50000],
    )

    assert isinstance(combined, CombinedProof)
    assert combined.datalog_proof.result is True
    assert combined.execution_trace.violations == []
    assert combined.is_consistent() is True
    assert combined.get_compliance_status() is True
