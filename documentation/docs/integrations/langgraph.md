# LangGraph

> A pre-built compliance state machine: retrieve → verify → format. Compose into larger graphs as a single node, or use the builder for full control.

---

## Install

```bash
pip install "regulog[langgraph]"
```

Source: [`regulog/integrations/langgraph.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/langgraph.py).

---

## Quick example

```python
import asyncio, json
from regulog_search import ZVectorSearchTool
from regulog_core import ComplianceVerifier
from regulog_integrations.langgraph import build_compliance_graph

regs = json.load(open("examples/data/fca_sample_regulations.json"))
search = ZVectorSearchTool()
search.load_regulations(regs)
verifier = ComplianceVerifier(search_tool=search)

graph = build_compliance_graph(search_tool=search, verifier=verifier)
final = asyncio.run(graph.ainvoke({
    "user_input": "I want to invest £50,000 in Bitcoin",
    "client_profile": {"knowledge_score": 2, "is_retail": True},
    "regulations": [],
    "compliance_result": {},
    "response": "",
}))
print(final["response"])
```

Runnable end-to-end as [`examples/langgraph_workflow.ipynb`](https://github.com/esploro-group/regulog/blob/main/examples/langgraph_workflow.ipynb).

---

## API reference

### `ComplianceState`

The graph's `TypedDict` schema. All five keys are required when invoking the graph.

| Key | Type | Set by | Read by |
| --- | --- | --- | --- |
| `user_input` | `str` | caller | `regulation_search`, `compliance_verify` |
| `client_profile` | `dict` | caller | `compliance_verify` |
| `regulations` | `list[dict]` | `regulation_search` | `compliance_verify`, `response_format` |
| `compliance_result` | `dict` | `compliance_verify` | `response_format` |
| `response` | `str` | `response_format` | caller |

The expected `client_profile` keys are `knowledge_score`, `liquid_assets`, `age`, `risk_tolerance`, `is_retail` — the same shape `ClientProfile` accepts. Defaults apply for missing keys.

### `ComplianceGraphBuilder`

Constructs the three-node compliance graph. Use this when you need to swap retrieval or verification:

```python
from regulog_integrations.langgraph import ComplianceGraphBuilder

builder = ComplianceGraphBuilder(
    search_tool=ZVectorSearchTool(index_path="./prod_regs"),
    verifier=ComplianceVerifier(),
)
graph = builder.build()  # returns a CompiledGraph
```

The graph topology is fixed:

```mermaid
graph LR
    Start --> A[regulation_search]
    A --> B[compliance_verify]
    B --> C[response_format]
    C --> End
```

To customise the topology, copy the builder's body and edit — the framework's `StateGraph` API is the right level of abstraction for that, not the regulog adapter.

### `build_compliance_graph()`

Convenience function — equivalent to `ComplianceGraphBuilder(...).build()`:

```python
graph = build_compliance_graph(search_tool=..., verifier=...)
```

Returns a `CompiledGraph` with `.ainvoke()` and `.invoke()`. Async is the supported path; sync is provided by LangGraph's compiled-graph wrapper.

---

## Patterns and recipes

### Compose into a larger workflow

The compiled graph is a `Runnable`. Drop it into another `StateGraph` as a single node:

```python
from langgraph.graph import StateGraph
parent = StateGraph(ParentState)
parent.add_node("compliance", build_compliance_graph())
parent.add_node("escalate", escalation_node)
parent.add_conditional_edges(
    "compliance",
    lambda s: "escalate" if not s["compliance_result"]["compliant"] else "respond",
)
```

The compliance subgraph runs to completion as one parent-graph step.

### Stream intermediate state

```python
async for chunk in graph.astream(initial_state):
    print(chunk)  # one entry per node completion
```

`astream` emits the state dict after each node returns, which is useful for operator UIs that need to display "retrieving regulations…" before the verification phase.

### Replace a single node

The builder's nodes are closures inside `build()`; to replace one (e.g. swap `response_format` for an LLM-based formatter), build the graph yourself:

```python
from langgraph.graph import StateGraph, END
g = StateGraph(ComplianceState)
g.add_node("regulation_search", builder.build().nodes["regulation_search"])  # not reliable — see below
```

> The compiled graph's `nodes` attribute is internal to LangGraph and not part of the stable surface. To replace nodes reliably, copy the closure bodies from `langgraph.py` and rebuild — the file is short and intentionally readable.

### Recover from verifier failure

The default graph has no error edges. To handle "search returned zero regulations" or "verifier raised":

```python
def safe_search(state):
    try:
        return regulation_search_node(state)
    except Exception as e:
        state["regulations"] = []
        state["compliance_result"] = {"error": str(e), "compliant": False, "violations": [], "regulations_cited": [], "proof_id": "ERROR"}
        return state
```

Wrap each node, or switch to LangGraph's `add_conditional_edges` for explicit error routing.

---

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ImportError: LangGraph is not installed` | Extra not installed. | `pip install "regulog[langgraph]"` |
| `KeyError: 'regulations'` mid-graph | Caller passed an incomplete initial state. | All five `ComplianceState` keys must be present at start, even if empty. |
| Graph runs but `compliance_result.compliant` is always `True` | Search returned no regulations (empty zvec, no `load_regulations()`). | Pre-populate the `ZVectorSearchTool` or point at a real index. |
| `astream` returns nothing | Confused with `ainvoke` (which returns the final state) — `astream` yields per-node, but completes silently if nodes never run. | Check the entry point and edge wiring. |

---

## Tests

```bash
pytest packages/regulog-integrations/tests/test_langgraph_adapter.py -v
pytest tests/integration/test_langgraph_adapter_integration.py -v
```

The integration test compiles the real graph and runs `ainvoke` on two scenarios (non-compliant Bitcoin/novice, compliant equity-fund/experienced), asserting the final state's `compliance_result.compliant` and `response` fields.

---

## Reading next

- [Architecture → Overview](../architecture/overview.md) — where the graph fits.
- [Components → RegulogEngine](../components/regulog-engine.md) — the underlying verification engine.
- [User Guide → Compliance Verification](../user-guide/compliance-verification.md).
