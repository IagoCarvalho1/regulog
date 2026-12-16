"""Unit tests for the CrewAI adapter (construction only; see test_e2e_crewai.py)."""

import pytest

pytest.importorskip("crewai", reason="crewai not installed")

from crewai import BaseLLM

from regulog_integrations.crewai import ComplianceAgent, ComplianceCrew


class NoCallLLM(BaseLLM):
    """An LLM that must not be called: these tests only build objects."""

    def __init__(self):
        super().__init__(model="no-call")

    def call(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("LLM called during construction")


class TestComplianceAgent:
    def test_agent_creation(self):
        agent = ComplianceAgent(llm=NoCallLLM())
        assert agent.agent.role == ComplianceAgent.DEFAULT_ROLE

    def test_agent_custom_role(self):
        agent = ComplianceAgent(role="Custom Role", llm=NoCallLLM())
        assert agent.agent.role == "Custom Role"


class TestComplianceCrew:
    def test_crew_creation(self):
        crew = ComplianceCrew(llm=NoCallLLM())
        assert len(crew.crew.agents) == 1
        assert len(crew.crew.tasks) == 2
        assert {t.name for t in crew.compliance_agent.agent.tools} == {
            "regulog_regulation_search", "regulog_compliance"}
        assert "{scenario}" in crew.verify_task.task.description
