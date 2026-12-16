"""End to end: regulog inside a real CrewAI ``Crew.kickoff()``.

The LLM is a ``crewai.BaseLLM`` subclass that replays scripted ReAct turns
(``Action:`` / ``Action Input:`` then ``Final Answer:``), so no API key is
used. CrewAI's own agent executor parses the turns, validates the arguments
against the tool schema, runs the tool and feeds the observation back. The
final turn echoes that observation, so the crew's output is the tool's.
The LLM's own decision-making is not exercised.
"""

import json

import pytest

pytest.importorskip("crewai", reason="crewai not installed")

from crewai import Agent, BaseLLM, Crew, Task
from crewai.tools import tool as crew_tool

from regulog_integrations.base import ComplianceGate
from regulog_integrations.crewai import ComplianceCrew, RegulogComplianceCrewTool


class ScriptedLLM(BaseLLM):
    """Replays fixed ReAct turns; ``{observation}`` is the last tool result."""

    def __init__(self, turns):
        super().__init__(model="scripted")
        self.turns = list(turns)
        self.calls = 0

    def call(self, messages, tools=None, callbacks=None, available_functions=None,
             from_task=None, from_agent=None, response_model=None):
        self.calls += 1
        turn = self.turns.pop(0)
        if "{observation}" in turn:
            # The newest message carrying the tool result (CrewAI may append an
            # instruction after it).
            texts = [m["content"] for m in messages] if isinstance(messages, list) else [messages]
            last = next(t for t in reversed(texts) if "Observation:" in (t or ""))
            observation = last.rsplit("Observation:", 1)[-1].strip()
            turn = turn.replace("{observation}", observation)
        return turn


def act(tool_name, args):
    return f"Thought: I must use the tool.\nAction: {tool_name}\nAction Input: {json.dumps(args)}"


FINAL = "Thought: I now know the final answer\nFinal Answer: {observation}"


def kickoff_one(tool, args):
    llm = ScriptedLLM([act(tool.name, args), FINAL])
    agent = Agent(role="Adviser", goal="Place compliant orders", backstory="Careful.",
                  llm=llm, tools=[tool], allow_delegation=False)
    task = Task(description="Place the client's order.", expected_output="The result.",
                agent=agent)
    out = Crew(agents=[agent], tasks=[task]).kickoff()
    assert llm.calls == 2
    return out.raw


@pytest.fixture
def gate(regulations, e2e):
    return ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE)


def guarded_tool(gate, book, e2e):
    return crew_tool("place_order")(gate.guard(book.place_order, describe=e2e.describe_order))


def test_guarded_action_blocked(gate, book, e2e):
    out = kickoff_one(guarded_tool(gate, book, e2e), e2e.BLOCK)
    e2e.assert_blocked_text(out)
    e2e.assert_blocked_payload(gate.decisions[-1])
    assert book.placed == []


def test_guarded_action_released(gate, book, e2e):
    gate.client_profile = e2e.EXPERIENCED
    out = kickoff_one(guarded_tool(gate, book, e2e), e2e.RELEASE)
    assert "ORDER PLACED" in out
    assert book.placed == [e2e.RELEASE]


def test_guarded_action_unknown_fails_closed(gate, book, e2e):
    out = kickoff_one(guarded_tool(gate, book, e2e), e2e.UNKNOWN)
    assert "ESCALATED" in out
    assert book.placed == []


def test_guarded_action_verifier_error_fails_closed(book, e2e):
    gate = ComplianceGate(verifier=e2e.FailingVerifier(), regulations=[])
    out = kickoff_one(guarded_tool(gate, book, e2e), e2e.RELEASE)
    assert "ESCALATED" in out and "rule engine unavailable" in out
    assert book.placed == []


def test_compliance_crew_uses_regulog_tools(regulations, e2e):
    """Regression: ComplianceCrew's agent had no tools, so regulog never ran."""
    scenario = "Put £50,000 of my savings into Bitcoin"
    llm = ScriptedLLM([
        act("regulog_regulation_search", {"query": scenario}),
        "Thought: I have the regulations\nFinal Answer: {observation}",
        act("regulog_compliance", {"scenario": scenario, "client_profile": e2e.NOVICE}),
        FINAL,
    ])
    crew = ComplianceCrew(llm=llm, regulations=regulations)
    assert [t.name for t in crew.compliance_agent.agent.tools] == [
        "regulog_regulation_search", "regulog_compliance"]
    out = crew.kickoff(inputs={"scenario": scenario, "client_profile": e2e.NOVICE})
    assert llm.calls == 4
    assert "'verdict': 'blocked'" in out.raw
    assert e2e.CRYPTO_RULE in out.raw and "REGULOG-" in out.raw
    # the scenario reached the task prompts (it used to be dropped)
    assert scenario in crew.verify_task.task.description


def test_compliance_crew_tool_released_and_error(regulations, e2e):
    tool = RegulogComplianceCrewTool(regulations=regulations)
    released = tool.run(scenario="Buy £15,000 of an equity index fund",
                        client_profile=e2e.EXPERIENCED)
    assert released["verdict"] == "released"
    failing = RegulogComplianceCrewTool(verifier=e2e.FailingVerifier(), regulations=[])
    out = failing.run(scenario="Buy £15,000 of an equity index fund", client_profile={})
    assert out["compliant"] is False and out["verdict"] == "escalated"
