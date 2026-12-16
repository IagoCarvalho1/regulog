"""End to end: regulog inside a real AutoGen ``AssistantAgent`` (autogen-agentchat 0.4+).

The model client is AutoGen's own ``ReplayChatCompletionClient``
(``autogen_ext.models.replay``) replaying a scripted ``FunctionCall``, so no
API key is used. AutoGen's agent parses the call, validates the arguments
against the ``FunctionTool`` schema, runs the tool and returns a
``ToolCallSummaryMessage``. The LLM's own decision-making is not exercised.
"""

import itertools
import json

import pytest

pytest.importorskip("autogen_agentchat", reason="autogen-agentchat not installed")

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import ToolCallSummaryMessage
from autogen_core import FunctionCall
from autogen_core.models import CreateResult, RequestUsage
from autogen_core.tools import FunctionTool
from autogen_ext.models.replay import ReplayChatCompletionClient

from regulog_integrations.base import ComplianceGate
from regulog_integrations.autogen import RegulogComplianceAssistant

MODEL_INFO = {"vision": False, "function_calling": True, "json_output": False,
              "family": "unknown", "structured_output": False}
_ids = itertools.count()


def scripted_call(name, args):
    return ReplayChatCompletionClient([CreateResult(
        finish_reason="function_calls",
        content=[FunctionCall(id=f"call-{next(_ids)}", name=name, arguments=json.dumps(args))],
        usage=RequestUsage(prompt_tokens=0, completion_tokens=0),
        cached=False,
    )], model_info=MODEL_INFO)


async def run_agent(agent):
    result = await agent.run(task="Please handle the client's request.")
    summaries = [m for m in result.messages if isinstance(m, ToolCallSummaryMessage)]
    assert len(summaries) == 1, result.messages
    return summaries[0].content


async def run_guarded(gate, book, e2e, args):
    tool = FunctionTool(gate.guard(book.place_order, describe=e2e.describe_order),
                        description="Place a buy order for the client.")
    agent = AssistantAgent("adviser", model_client=scripted_call("place_order", args), tools=[tool])
    return await run_agent(agent)


@pytest.fixture
def gate(regulations, e2e):
    return ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE)


@pytest.mark.asyncio
async def test_guarded_action_blocked(gate, book, e2e):
    e2e.assert_blocked_text(await run_guarded(gate, book, e2e, e2e.BLOCK))
    e2e.assert_blocked_payload(gate.decisions[-1])
    assert book.placed == []


@pytest.mark.asyncio
async def test_guarded_action_released(gate, book, e2e):
    gate.client_profile = e2e.EXPERIENCED
    assert (await run_guarded(gate, book, e2e, e2e.RELEASE)).startswith("ORDER PLACED")
    assert book.placed == [e2e.RELEASE]


@pytest.mark.asyncio
async def test_guarded_action_unknown_fails_closed(gate, book, e2e):
    assert "ESCALATED" in await run_guarded(gate, book, e2e, e2e.UNKNOWN)
    assert book.placed == []


@pytest.mark.asyncio
async def test_guarded_action_verifier_error_fails_closed(book, e2e):
    gate = ComplianceGate(verifier=e2e.FailingVerifier(), regulations=[])
    out = await run_guarded(gate, book, e2e, e2e.RELEASE)
    assert "ESCALATED" in out and "rule engine unavailable" in out
    assert book.placed == []


@pytest.mark.asyncio
async def test_assistant_verify_compliance_blocks(regulations, e2e):
    client = scripted_call("verify_compliance", {
        "scenario": "Put £50,000 of my savings into Bitcoin", "client_profile": e2e.NOVICE})
    assistant = RegulogComplianceAssistant(model_client=client, regulations=regulations)
    out = await run_agent(assistant.agent)
    assert "'verdict': 'blocked'" in out
    assert e2e.CRYPTO_RULE in out and "REGULOG-" in out


@pytest.mark.asyncio
async def test_assistant_verify_compliance_releases(regulations, e2e):
    client = scripted_call("verify_compliance", {
        "scenario": "Put £15,000 into a global equity index fund", "client_profile": e2e.EXPERIENCED})
    out = await run_agent(RegulogComplianceAssistant(model_client=client,
                                                     regulations=regulations).agent)
    assert "'verdict': 'released'" in out and "'compliant': True" in out


@pytest.mark.asyncio
async def test_assistant_verifier_error_fails_closed(e2e):
    client = scripted_call("verify_compliance", {"scenario": "Buy an equity index fund"})
    assistant = RegulogComplianceAssistant(model_client=client, verifier=e2e.FailingVerifier(),
                                           regulations=[])
    out = await run_agent(assistant.agent)
    assert "'compliant': False" in out and "rule engine unavailable" in out
