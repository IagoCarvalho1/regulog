"""End to end: regulog inside a real LangChain agent (``langchain.agents.create_agent``).

The model is LangChain's own ``GenericFakeChatModel`` replaying scripted
``AIMessage`` tool calls, so no API key is used. The agent loop, tool-call
dispatch, argument validation and ``ToolMessage`` plumbing are LangChain's.
The LLM's own decision-making is not exercised.
"""

import itertools
import json

import pytest

pytest.importorskip("langchain", reason="langchain not installed")

from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import StructuredTool

from regulog_integrations.base import ComplianceGate
from regulog_integrations.langchain import RegulogComplianceTool

_ids = itertools.count()


class ScriptedToolModel(GenericFakeChatModel):
    """GenericFakeChatModel that accepts bind_tools (the agent calls it)."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"c{next(_ids)}"}])


def run_agent(tools, tool_name, args):
    model = ScriptedToolModel(messages=iter([call(tool_name, **args), AIMessage(content="done")]))
    agent = create_agent(model=model, tools=tools)
    state = agent.invoke({"messages": [("user", "Please place the order.")]})
    results = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    assert len(results) == 1
    return results[0].content


@pytest.fixture
def guarded(regulations, book, e2e):
    gate = ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE)
    tool = StructuredTool.from_function(gate.guard(book.place_order, describe=e2e.describe_order))
    return gate, tool


def test_guarded_action_blocked_in_agent(guarded, book, e2e):
    gate, tool = guarded
    out = run_agent([tool], "place_order", e2e.BLOCK)
    e2e.assert_blocked_text(out)
    e2e.assert_blocked_payload(gate.decisions[-1])
    assert book.placed == []


def test_guarded_action_released_in_agent(guarded, book, e2e):
    gate, tool = guarded
    gate.client_profile = e2e.EXPERIENCED
    out = run_agent([tool], "place_order", e2e.RELEASE)
    assert out.startswith("ORDER PLACED")
    assert gate.decisions[-1]["verdict"] == "released"
    assert book.placed == [e2e.RELEASE]


def test_guarded_action_unknown_product_fails_closed(guarded, book, e2e):
    out = run_agent([guarded[1]], "place_order", e2e.UNKNOWN)
    assert "ESCALATED" in out
    assert book.placed == []


def test_guarded_action_verifier_error_fails_closed(book, e2e):
    gate = ComplianceGate(verifier=e2e.FailingVerifier(), regulations=[])
    tool = StructuredTool.from_function(gate.guard(book.place_order, describe=e2e.describe_order))
    out = run_agent([tool], "place_order", e2e.RELEASE)
    assert "ESCALATED" in out and "rule engine unavailable" in out
    assert book.placed == []


def test_compliance_tool_in_agent_blocks_and_releases(regulations, e2e):
    tool = RegulogComplianceTool(regulations=regulations)
    blocked = json.loads(run_agent([tool], "regulog_compliance", {
        "scenario": "Buy £50,000 of Bitcoin", "client_profile": e2e.NOVICE,
    }))
    e2e.assert_blocked_payload(blocked)

    released = tool.invoke({"scenario": "Buy £15,000 of an equity index fund",
                            "client_profile": e2e.EXPERIENCED})
    assert released["verdict"] == "released" and released["compliant"] is True


def test_compliance_tool_schema_is_what_the_model_sees():
    """Regression: the model was shown a single ``kwargs`` argument."""
    from langchain_core.utils.function_calling import convert_to_openai_tool

    params = convert_to_openai_tool(RegulogComplianceTool())["function"]["parameters"]
    assert set(params["properties"]) == {"scenario", "client_profile"}


def test_tool_invoke_works():
    """Regression: overriding BaseTool.run broke ``tool.invoke``."""
    out = RegulogComplianceTool().invoke({"scenario": "Buy Bitcoin", "client_profile": {}})
    assert out["compliant"] is False and out["verdict"] == "escalated"  # no rules: fail closed


def test_pinned_profile_beats_model_supplied_profile(regulations, e2e):
    tool = RegulogComplianceTool(regulations=regulations, client_profile=e2e.NOVICE)
    out = tool.invoke({"scenario": "Buy £50,000 of Bitcoin",
                       "client_profile": {"knowledge_score": 5, "is_retail": False}})
    e2e.assert_blocked_payload(out)


def test_compliance_tool_error_fails_closed(e2e):
    tool = RegulogComplianceTool(verifier=e2e.FailingVerifier(), regulations=[])
    out = tool.invoke({"scenario": "Buy £15,000 of an equity index fund", "client_profile": {}})
    assert out["compliant"] is False and "rule engine unavailable" in out["escalation_reasons"][0]
