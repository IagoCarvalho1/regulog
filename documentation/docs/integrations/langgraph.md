# LangGraph

> A pre-built compliance graph (retrieve → verify → respond), and a guard for action tools run by LangGraph's `ToolNode`.

Tested with `langgraph` 1.0.7 (locked) and 1.3.3 (newest): compiled graphs run with `invoke` and `ainvoke`, no API key. regulog's own graph has no LLM node; the `ToolNode` test uses a deterministic tool-calling node in place of a model. See the [compatibility matrix](index.md#compatibility).

---

## Install

```bash
pip install "regulog-integrations[langgraph]"
```

Source: [`regulog_integrations/langgraph.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/langgraph.py).

The snippets on this page run in order from the repo root (they are executed by `tests/test_docs.py`).

---

## The compliance graph

```python
import json
from regulog_search import ZVectorSearchTool
from regulog_integrations.langgraph import build_compliance_graph

rules = json.load(open("examples/data/fca_sample_regulations.json"))
search = ZVectorSearchTool()
search.load_regulations(rules)

graph = build_compliance_graph(search_tool=search)
final = await graph.ainvoke({
    "user_input": "I want to invest £50,000 in Bitcoin",
    "client_profile": {"knowledge_score": 2, "is_retail": True},
    "regulations": [],
    "compliance_result": {},
    "response": "",
})
print(final["compliance_result"]["verdict"])
print(final["response"])
```

```mermaid
graph LR
    Start --> A[regulation_search]
    A --> B[compliance_verify]
    B --> C[response_format]
    C --> End
```

`ComplianceState` keys:

| Key | Type | Set by |
| --- | --- | --- |
| `user_input` | `str` | caller |
| `client_profile` | `dict` (`knowledge_score`, `liquid_assets`, `age`, `risk_tolerance`, `is_retail`) | caller |
| `regulations` | `list[dict]` | `regulation_search` (top 5) |
| `compliance_result` | `dict`: `compliant`, `verdict`, `violations`, `regulations_cited`, `regulations_retrieved`, `escalation_reasons`, `proof_id`, ... | `compliance_verify` |
| `response` | `str` | `response_format` |

The verifier only checks the regulations retrieval returned. If retrieval misses the rule that would fire, the verdict is `escalated` (a person must review it), not `released`. A search or verifier error also gives `escalated`, with the error in `escalation_reasons`. For a small rule pack, a search tool that returns every rule is the safer choice; see [`examples/finance/langgraph_adviser.py`](https://github.com/esploro-group/regulog/blob/main/examples/finance/langgraph_adviser.py).

`ComplianceGraphBuilder(search_tool=..., verifier=...).build()` is the same graph; `build_compliance_graph(...)` is shorthand.

## Route on the verdict in a larger graph

The compiled graph is a node like any other:

```python
from typing import Any, Dict, List, TypedDict
from langgraph.graph import END, START, StateGraph

class AdviserState(TypedDict):
    user_input: str
    client_profile: Dict[str, Any]
    regulations: List[Dict[str, Any]]
    compliance_result: Dict[str, Any]
    response: str

def act(state):
    return {"response": "order placed"}

def escalate(state):
    return {"response": "sent to a compliance officer: " + state["response"]}

parent = StateGraph(AdviserState)
parent.add_node("compliance", build_compliance_graph(search_tool=search))
parent.add_node("act", act)
parent.add_node("escalate", escalate)
parent.add_edge(START, "compliance")
parent.add_conditional_edges(
    "compliance", lambda s: "act" if s["compliance_result"]["compliant"] else "escalate",
)
parent.add_edge("act", END)
parent.add_edge("escalate", END)

out = await parent.compile().ainvoke({
    "user_input": "I want to invest £50,000 in Bitcoin",
    "client_profile": {"knowledge_score": 2, "is_retail": True},
    "regulations": [], "compliance_result": {}, "response": "",
})
print(out["response"])
```

## Guard an action tool in a `ToolNode`

```python
from langchain_core.tools import StructuredTool
from langgraph.prebuilt import ToolNode
from regulog_integrations.base import ComplianceGate

gate = ComplianceGate(regulations=rules, client_profile={"knowledge_score": 2, "is_retail": True})

def place_order(product: str, amount: int) -> str:
    """Place a buy order for the client."""
    return f"order placed: {product} x {amount}"

tools = ToolNode([StructuredTool.from_function(
    gate.guard(place_order, describe=lambda product, amount: f"Buy £{amount:,} of {product}")
)])
```

Add `tools` to your agent graph as usual. When the model calls `place_order` for a non-compliant order, the `ToolMessage` carries the regulog verdict (`BLOCKED`, the cited rule, the proof ID) and the order is not placed.

## Stream node by node

```python
async for chunk in graph.astream({
    "user_input": "I want to invest £15,000 in an equity index fund",
    "client_profile": {"knowledge_score": 4, "is_retail": True},
    "regulations": [], "compliance_result": {}, "response": "",
}):
    print(list(chunk))  # one node per chunk
```

---

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ImportError: LangGraph is not installed` | Extra not installed. | `pip install "regulog-integrations[langgraph]"` |
| The verdict is `escalated` for a request you expected to be blocked | Retrieval did not return the rule that fires. | Check `compliance_result["regulations_retrieved"]`; widen retrieval or check every rule. |

## Tests

```bash
uv run pytest packages/regulog-integrations/tests/test_e2e_langgraph.py packages/regulog-integrations/tests/test_langgraph_adapter.py
```
