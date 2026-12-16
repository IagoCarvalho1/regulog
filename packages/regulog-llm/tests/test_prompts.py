"""Unit tests for the compliance prompt builder."""

from __future__ import annotations

from regulog_llm.prompts import CompliancePromptBuilder
from regulog_runtime.proof_generator import ProofGenerationContext


def _sample_context() -> ProofGenerationContext:
    return ProofGenerationContext(
        scenario={"product": "cryptocurrency", "amount": 50000},
        regulations=[
            {"id": "COBS_10_2_1R", "text": "Appropriateness rule", "relevance": 0.92},
            {"id": "COBS_9_2_1R", "text": "Suitability rule", "relevance": 0.81},
        ],
        client_profile={
            "client_id": "C1",
            "client_type": "retail",
            "knowledge_scores": {"cryptocurrency": 2},
            "financial_situation": {"liquid_assets": 100000, "annual_income": 60000},
            "risk_tolerance": "moderate",
            "investment_experience": "novice",
        },
    )


def test_builder_constructs_with_examples_default() -> None:
    builder = CompliancePromptBuilder()
    assert builder.include_examples is True


def test_builder_constructs_without_examples() -> None:
    builder = CompliancePromptBuilder(include_examples=False)
    assert builder.include_examples is False


def test_combined_prompt_is_non_empty_and_includes_key_sections() -> None:
    builder = CompliancePromptBuilder()
    prompt = builder.build_combined_prompt(_sample_context())

    assert isinstance(prompt, str)
    assert len(prompt) > 500  # combined prompt with examples is sizeable

    # Each major section header should be present.
    assert "regulog Compliance Verification Code Generation" in prompt
    assert "# Relevant Regulations" in prompt
    assert "# Client Scenario" in prompt
    assert "# Task" in prompt
    assert "# Output Format" in prompt
    # Examples on by default → example header should be present.
    assert "# Example Format" in prompt


def test_combined_prompt_drops_examples_when_disabled() -> None:
    builder = CompliancePromptBuilder(include_examples=False)
    prompt = builder.build_combined_prompt(_sample_context())

    assert "# Example Format" not in prompt
    # But the rest of the structure remains intact.
    assert "# Output Format" in prompt


def test_combined_prompt_contains_scenario_and_client_data() -> None:
    builder = CompliancePromptBuilder()
    prompt = builder.build_combined_prompt(_sample_context())

    assert "cryptocurrency" in prompt
    assert "£50,000" in prompt
    assert "C1" in prompt
    assert "COBS_10_2_1R" in prompt


def test_datalog_only_prompt_is_non_empty() -> None:
    builder = CompliancePromptBuilder()
    prompt = builder.build_datalog_only_prompt(_sample_context())

    assert isinstance(prompt, str)
    assert "Datalog" in prompt
    assert "cryptocurrency" in prompt


def test_squirrel_only_prompt_is_non_empty() -> None:
    builder = CompliancePromptBuilder()
    prompt = builder.build_squirrel_only_prompt(_sample_context())

    assert isinstance(prompt, str)
    assert "Squirrel" in prompt
    assert "audit" in prompt.lower()
