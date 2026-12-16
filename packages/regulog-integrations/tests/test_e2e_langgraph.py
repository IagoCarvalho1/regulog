"""End to end: regulog inside real LangGraph graphs.

Two shapes, both compiled and run by LangGraph itself:

* ``build_compliance_graph()``: regulog's own three-node graph
  (regulation_search -> compliance_verify -> response_format). It has no LLM
  step.
* A ``StateGraph`` with a deterministic tool-calling node and LangGraph's
  prebuilt ``ToolNode`` executing a ``ComplianceGate``-guarded action. The
  tool-calling node stands in for an LLM; the LLM step is not exercised.
"""

from types import SimpleNamespace

import pytest

pytest.importorskip("langgraph", reason="langgraph not installed")

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from regulog_core import ComplianceVerifier
from regulog_integrations.base import ComplianceGate
from regulog_integrations.langgraph import build_compliance_graph


class AllRules:
    """A search tool returning the whole (small) sample rule pack."""

    def __init__(self, regulations):
        self.regs = [SimpleNamespace(domain="financial_services", authority="FCA", title="",
                                     **{k: r[k] for k in ("id", "text")}) for r in regulations]

    async def search(self, query, top_k=5, domain=None):
        return list(self.regs)


class BrokenSearch:
    async def search(self, query, top_k=5, domain=None):
        raise ConnectionError("vector index unreachable")


async def run_graph(search, user_input, profile, verifier=None):
    graph = build_compliance_graph(search_tool=search, verifier=verifier or ComplianceVerifier())
    return await graph.ainvoke({"user_input": user_input, "client_profile": profile,
                                "regulations": [], "compliance_result": {}, "response": ""})


@pytest.mark.asyncio
async def test_compliance_graph_blocks_with_citation(regulations, e2e):
    state = await run_graph(AllRules(regulations), "Put £50,000 of my savings into Bitcoin", e2e.NOVICE)
    e2e.assert_blocked_payload(state["compliance_result"])
    assert "I cannot recommend this investment." in state["response"]
    assert f"[{e2e.CRYPTO_RULE}]" in state["response"]
    assert state["compliance_result"]["proof_id"] in state["response"]


@pytest.mark.asyncio
async def test_compliance_graph_releases(regulations, e2e):
    state = await run_graph(AllRules(regulations), "Put £15,000 into a global equity index fund",
                            e2e.EXPERIENCED)
    assert state["compliance_result"]["verdict"] == "released"
    assert state["compliance_result"]["compliant"] is True
    assert "appears compliant" in state["response"]


@pytest.mark.asyncio
async def test_compliance_graph_unknown_product_escalates(regulations, e2e):
    state = await run_graph(AllRules(regulations), "Put £5,000 into a mystery product", e2e.NOVICE)
    assert state["compliance_result"]["verdict"] == "escalated"
    assert "review by a person" in state["response"]


@pytest.mark.asyncio
async def test_compliance_graph_search_error_fails_closed(e2e):
    state = await run_graph(BrokenSearch(), "Put £15,000 into a global equity index fund",
                            e2e.EXPERIENCED)
    result = state["compliance_result"]
    assert result["compliant"] is False and result["verdict"] == "escalated"
    assert "vector index unreachable" in result["escalation_reasons"][0]
    assert "review by a person" in state["response"]


@pytest.mark.asyncio
async def test_compliance_graph_verifier_error_fails_closed(regulations, e2e):
    state = await run_graph(AllRules(regulations), "Put £15,000 into a global equity index fund",
                            e2e.EXPERIENCED, verifier=e2e.FailingVerifier())
    assert state["compliance_result"]["verdict"] == "escalated"
    assert "rule engine unavailable" in state["compliance_result"]["escalation_reasons"][0]


def tool_node_graph(tool, args):
    """START -> deterministic tool-calling node -> ToolNode -> END."""

    def decide(state: MessagesState):
        return {"messages": [AIMessage(content="", tool_calls=[
            {"name": tool.name, "args": args, "id": "call-1"}])]}

    g = StateGraph(MessagesState)
    g.add_node("decide", decide)
    g.add_node("tools", ToolNode([tool]))
    g.add_edge(START, "decide")
    g.add_edge("decide", "tools")
    g.add_edge("tools", END)
    return g.compile()


@pytest.fixture
def gate(regulations, e2e):
    return ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE)


@pytest.mark.parametrize("mode", ["invoke", "ainvoke"])
@pytest.mark.asyncio
async def test_tool_node_guard(gate, book, e2e, mode):
    tool = StructuredTool.from_function(gate.guard(book.place_order, describe=e2e.describe_order))

    async def run(args):
        graph = tool_node_graph(tool, args)
        start = {"messages": [("user", "place it")]}
        state = await graph.ainvoke(start) if mode == "ainvoke" else graph.invoke(start)
        return [m for m in state["messages"] if isinstance(m, ToolMessage)][0].content

    e2e.assert_blocked_text(await run(e2e.BLOCK))           # (a) blocked, cited, proof id
    assert book.placed == []
    gate.client_profile = e2e.EXPERIENCED
    assert (await run(e2e.RELEASE)).startswith("ORDER PLACED")  # (b) released
    assert book.placed == [e2e.RELEASE]
    assert "ESCALATED" in await run(e2e.UNKNOWN)            # (c) unknown fails closed
    assert book.placed == [e2e.RELEASE]
