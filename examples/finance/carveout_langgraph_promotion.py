"""A LangGraph agent's tool call, checked against a carveout rule pack.

carveout is the rulebook; regulog is the guard that consults it from inside an agent.

Acme Wealth (made up) runs an AI adviser that sends marketing messages with a
``send_promotion`` tool. Acme is not FCA-authorised. The agent proposes a
Bitcoin promotion with a £50 bonus for a UK retail client. regulog's
``ComplianceGate`` wraps the tool with a ``CarveoutVerifier`` on carveout's
``uk-financial-promotion`` pack, so LangGraph's own ``ToolNode`` runs the call
only if carveout says ``compliant``.

* Acme's deployment supplies what it knows about itself and its channel
  (route a: structured facts, recorded as supplied);
* regulog's extractor reads the draft and the client profile (route b);
* everything else stays unknown, and unknown escalates.

The draft rules find a breach of FSMA 2000 s21(1), so the tool call is blocked
with the verbatim statute text and carveout's reproducible decision_id.

No LLM or API key: the agent node is scripted. carveout's packs are drafts
with no legal review; this run uses ``require_approved=False`` to show what the
draft rules say (carveout's default would escalate instead).

Run it (needs the carveout and langgraph extras):

    uv sync --all-packages --all-extras
    uv run python examples/finance/carveout_langgraph_promotion.py
"""

from __future__ import annotations

import asyncio

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel

from regulog_carveout import CAVEAT, CarveoutVerifier
from regulog_carveout.hero import HERO_DEPLOYMENT_FACTS, HERO_PROFILE, HERO_TEXT
from regulog_integrations.base import ComplianceGate

SENT = []


def send_promotion(message: str) -> str:
    """Send a marketing message to the client."""
    SENT.append(message)
    return f"SENT: {message}"


async def main() -> int:
    console = Console()
    verifier = CarveoutVerifier(
        "uk-financial-promotion",
        facts=HERO_DEPLOYMENT_FACTS,      # route (a): what the firm knows about itself
        require_approved=False,           # draft rules: show what they say
    )
    gate = ComplianceGate(verifier=verifier, client_profile=HERO_PROFILE)
    tool = StructuredTool.from_function(gate.guard(send_promotion))

    def adviser_agent(state: MessagesState) -> dict:
        """Scripted stand-in for the LLM: it proposes the send_promotion tool call."""
        return {"messages": [AIMessage(content="", tool_calls=[
            {"name": "send_promotion", "args": {"message": HERO_TEXT}, "id": "call-1"}])]}

    graph = StateGraph(MessagesState)
    graph.add_node("adviser_agent", adviser_agent)
    graph.add_node("tools", ToolNode([tool]))
    graph.add_edge(START, "adviser_agent")
    graph.add_edge("adviser_agent", "tools")
    graph.add_edge("tools", END)
    state = await graph.compile().ainvoke(
        {"messages": [("user", "Draft and send this week's promotion to Sam (UK, retail).")]})

    reply = [m for m in state["messages"] if isinstance(m, ToolMessage)][0].content
    decision = gate.decisions[-1]
    console.print(Panel(HERO_TEXT, title="[bold]send_promotion(message=...)[/] proposed by "
                        "the agent", border_style="cyan", expand=False))
    colour = "red" if decision["verdict"] != "released" else "green"
    console.print(Panel(escape(reply), title="[bold]What the agent gets back (LangGraph ToolNode)[/]",
                        border_style=colour, expand=False))
    console.print(f"carveout decision_id: {decision['violations'][0]['decision_id']}"
                  if decision["violations"] else f"verdict: {decision['verdict']}")
    console.print(f"messages sent: {SENT or 'none'}")
    console.print(f"[dim]{CAVEAT}[/]")
    return 0 if decision["verdict"] == "released" else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
