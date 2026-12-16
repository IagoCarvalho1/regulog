"""Unit tests for CrewAI adapter."""

import os

import pytest

pytest.importorskip("crewai", reason="crewai not installed")

from regulog_integrations.crewai import ComplianceAgent, ComplianceCrew


@pytest.fixture(autouse=True)
def _dummy_openai_key(monkeypatch):
    """CrewAI resolves a default OpenAI LLM at Agent construction time.

    These tests only build agents and crews (no network calls), so a
    placeholder key is enough to satisfy that eager check.
    """
    if not os.environ.get("OPENAI_API_KEY"):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-placeholder")


class TestComplianceAgent:
    """Test ComplianceAgent creation."""

    def test_agent_creation(self):
        """ComplianceAgent wraps a CrewAI Agent."""
        agent = ComplianceAgent()
        assert agent.agent is not None
        assert agent.agent.role == ComplianceAgent.DEFAULT_ROLE

    def test_agent_custom_role(self):
        """ComplianceAgent accepts custom role."""
        agent = ComplianceAgent(role="Custom Role")
        assert agent.agent.role == "Custom Role"


class TestComplianceCrew:
    """Test ComplianceCrew creation."""

    def test_crew_creation(self):
        """ComplianceCrew assembles agents and tasks."""
        crew = ComplianceCrew()
        assert crew.crew is not None
        assert len(crew.crew.agents) >= 1
        assert len(crew.crew.tasks) == 2
