"""Unit tests for AutoGen adapter."""

import pytest
from unittest.mock import MagicMock

pytest.importorskip("autogen", reason="autogen not installed")

from regulog_integrations.autogen import register_compliance_tools, RegulogComplianceAssistant


class TestRegisterComplianceTools:
    """Test tool registration with AutoGen agent."""

    def test_register_tools(self, monkeypatch):
        """Tools are registered on the agent."""
        mock_agent = MagicMock()
        mock_agent.register_function = MagicMock()

        register_compliance_tools(mock_agent)

        call_args = mock_agent.register_function.call_args
        assert call_args is not None
        function_map = call_args.kwargs.get("function_map", call_args[1].get("function_map"))
        assert "search_regulations" in function_map
        assert "verify_compliance" in function_map
        assert "format_response" in function_map


class TestRegulogComplianceAssistant:
    """Test RegulogComplianceAssistant creation."""

    def test_assistant_creation(self):
        """AssistantAgent is created with compliance system message."""
        assistant = RegulogComplianceAssistant()
        assert assistant.agent is not None
        assert "regulatory-aligned" in assistant.agent.system_message.lower()
