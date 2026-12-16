"""Unit tests for the AutoGen adapter (construction only; see test_e2e_autogen.py)."""

import pytest

pytest.importorskip("autogen_agentchat", reason="autogen-agentchat not installed")

from autogen_core.tools import FunctionTool
from autogen_ext.models.replay import ReplayChatCompletionClient

from regulog_integrations.autogen import RegulogComplianceAssistant, compliance_tools


def test_compliance_tools_are_function_tools():
    tools = compliance_tools()
    assert all(isinstance(t, FunctionTool) for t in tools)
    assert [t.name for t in tools] == ["search_regulations", "verify_compliance", "format_response"]
    params = tools[1].schema["parameters"]
    assert set(params["properties"]) == {"scenario", "client_profile"}


def test_assistant_creation():
    info = {"vision": False, "function_calling": True, "json_output": False,
            "family": "unknown", "structured_output": False}
    client = ReplayChatCompletionClient(["hi"], model_info=info)
    assistant = RegulogComplianceAssistant(model_client=client)
    assert assistant.agent.name == "regulog_compliance_assistant"
    assert "regulatory-aligned" in assistant.agent._system_messages[0].content.lower()
