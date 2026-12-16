# LangChain

> Wrap regulog components as LangChain `BaseTool` subclasses, plug them into agents, chains, and runnables.

---

## Install

```bash
pip install "regulog[langchain]"
```

This adds `langchain>=0.1.0` and `langchain-community>=0.0.20` to your environment alongside `regulog`. Source: [`regulog/integrations/langchain.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/langchain.py).

---

## Quick example

```python
import asyncio, json
from regulog_search import ZVectorSearchTool
from regulog_core import ComplianceVerifier
from regulog_integrations.langchain import RegulogComplianceTool

regs = json.load(open("examples/data/fca_sample_regulations.json"))
search = ZVectorSearchTool()
search.load_regulations(regs)
verifier = ComplianceVerifier(search_tool=search)

tool = RegulogComplianceTool(verifier=verifier)
result = asyncio.run(tool.run(
    scenario="I want to invest £50,000 in Bitcoin",
    client_profile={"knowledge_score": 2, "is_retail": True},
))
print(result["compliant"], result["proof_id"])
```

Runnable end-to-end as [`examples/langchain_compliance.ipynb`](https://github.com/esploro-group/regulog/blob/main/examples/langchain_compliance.ipynb).

---

## API reference

The adapter exposes four public symbols. All are LangChain-native (subclasses of `BaseTool` or first-class runnables) so they work directly inside `AgentExecutor`, `Chain`, or `RunnableSequence`.

### `RegulogComplianceTool`

A `BaseTool` that runs the framework-agnostic `ComplianceVerifier` and returns a result dict.

| Attribute | Value |
| --- | --- |
| `name` | `"regulog_compliance"` |
| `description` | Verify whether an investment scenario is compliant with regulations. |
| `_run(scenario, client_profile)` | sync → returns dict |
| `_arun(scenario, client_profile)` | async → returns dict |
| `run(scenario, client_profile)` | async convenience entry point |

Return shape:

```json
{
  "compliant": false,
  "violations": [{"predicate": "...", "args": [...], "message": "..."}],
  "regulations_cited": ["COBS_22_2_1R", "..."],
  "proof_id": "regulog-..."
}
```

Constructor: `RegulogComplianceTool(verifier: Optional[ComplianceVerifier] = None)`. Pass a pre-configured verifier when you want control over the search tool or the regulation set.

### `RegulogRegulationRetriever`

A `BaseTool` that wraps `ZVectorSearchTool.search()` for use inside retrieval chains.

| Attribute | Value |
| --- | --- |
| `name` | `"regulog_regulation_retriever"` |
| `_arun(query, top_k)` | async → list of regulation dicts |

Return shape:

```json
[
  {"id": "COBS_22_2_1R", "title": "Cryptoassets: Risk warnings",
   "text": "...", "domain": "financial_services",
   "rule_type": "mandatory", "authority": "FCA", "relevance_score": 0.87}
]
```

Constructor: `RegulogRegulationRetriever(search_tool: Optional[ZVectorSearchTool] = None)`.

### `RegulogDatalogExecutor`

A `BaseTool` that runs an arbitrary Datalog program against ground facts using `PythonDatalogBackend`. Useful when an upstream agent has *generated* a Datalog program (e.g. via the Claude Agent SDK's compliance-proof-generator skill) and you want LangChain to execute it.

| Attribute | Value |
| --- | --- |
| `name` | `"regulog_datalog_executor"` |
| `_run(datalog_code, facts)` | sync → dict |

`facts` is a list of strings like `"is_high_risk(true)"`, `"investment_amount(50000)"`. Trailing periods are optional. Return shape:

```json
{
  "violations": [...],
  "derived_facts": ["violation_crypto(CLIENT).", "..."],
  "facts": ["is_high_risk(true).", "..."]
}
```

### `RegulogComplianceChain`

A pre-built composite that runs retriever → verifier → formatter:

```python
from regulog_integrations.langchain import (
    RegulogRegulationRetriever, RegulogComplianceTool, RegulogComplianceChain,
)

chain = RegulogComplianceChain(
    retriever=RegulogRegulationRetriever(search_tool=search),
    verifier=RegulogComplianceTool(verifier=verifier),
)
result = await chain.arun({
    "scenario": "I want to invest £50,000 in Bitcoin",
    "client_profile": {"knowledge_score": 2, "is_retail": True},
})
print(result["response"])
```

Result shape includes `response` (formatted text), `regulations` (retrieved regs), plus the standard verification dict.

---

## Patterns and recipes

### Use inside an `AgentExecutor`

```python
from langchain.agents import AgentExecutor, create_react_agent
from regulog_integrations.langchain import RegulogComplianceTool, RegulogRegulationRetriever

tools = [RegulogComplianceTool(verifier=verifier), RegulogRegulationRetriever(search_tool=search)]
agent = create_react_agent(llm=my_llm, tools=tools, prompt=my_prompt)
executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
executor.invoke({"input": "Can my client invest £50k in Bitcoin?"})
```

The agent will pick up the `name` and `description` metadata and call `verify_compliance` and `regulation_retriever` as it sees fit. The output schema is fixed and stable regardless of how the LLM phrases the call.

### Async batch verification

```python
import asyncio
results = await asyncio.gather(*[
    tool.run(scenario=s, client_profile=p) for s, p in scenarios
])
```

The verifier is async-native, so concurrent calls fan out cleanly. `PythonDatalogBackend` is per-call, so concurrency is safe.

### Pre-loaded regulations

For tests and demos: load regulations into a single `ZVectorSearchTool` and share it across tools to avoid repeated index loads.

```python
search = ZVectorSearchTool()
search.load_regulations(regs)

verifier = ComplianceVerifier(search_tool=search)
compliance_tool = RegulogComplianceTool(verifier=verifier)
retriever = RegulogRegulationRetriever(search_tool=search)
```

---

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ImportError: LangChain is not installed` | Extra not installed. | `pip install "regulog[langchain]"` |
| `RegulogComplianceTool` returns `compliant=True` for an obvious violation | `ZVectorSearchTool` returned no regulations (zvec index empty) → no violation rules built. | Call `search.load_regulations([...])` to populate the keyword fallback, or point `ZVectorSearchTool(index_path=...)` at a populated zvec index. |
| Pydantic v1/v2 errors instantiating tools | Mixing langchain-core versions. | Pin to `langchain-core>=0.1` and ensure `pydantic>=2`. |
| Agent never calls `regulog_compliance` | The model's prompt template doesn't surface the tool's description. | Inspect the prompt; many ReAct templates require a `{tools}` placeholder that includes both name and description. |

---

## Tests

Both unit and integration tests ship with the package:

```bash
pytest packages/regulog-integrations/tests/test_langchain_adapter.py -v
pytest tests/integration/test_langchain_adapter_integration.py -v
```

The integration test (`tests/integration/test_langchain_adapter_integration.py`) loads the FCA sample regulations, instantiates real LangChain tools with a real verifier, and asserts that a novice retail crypto scenario produces `compliant=False` end-to-end. No mocks.

---

## Reading next

- [Components → RegulogEngine](../components/regulog-engine.md) — the underlying engine these tools wrap.
- [User Guide → Compliance Verification](../user-guide/compliance-verification.md) — the framework-agnostic story.
- [Architecture → Extending regulog](../architecture/extending-regulog.md) — adapter contract for new frameworks.
