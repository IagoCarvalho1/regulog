# regulog-integrations

> Framework adapters for [regulog](https://github.com/esploro-group/regulog). Drop the verification kernel into LangChain, LangGraph, CrewAI, AutoGen, and Claude Agent SDK pipelines without rewriting your agent code.

`regulog-integrations` is the bridge layer of the regulog toolkit. It does not invent a new agent framework — it surfaces the regulog compliance verifier and regulation retriever as native primitives in whichever framework you already use.

Each adapter wraps the same underlying components from [`regulog-core`](../regulog-core/) (the verifier) and [`regulog-search`](../regulog-search/) (regulation retrieval), so you get identical proofs and citations regardless of the host framework.

## Install

> **Not yet on PyPI.** Install from a source checkout: `uv sync --all-packages`
> at the repo root, or `pip install -e packages/regulog-integrations`. The `pip install` lines
> below show the intended package and extras names.

The package itself is small. Each framework is an opt-in extra so missing dependencies do not break the import:

```bash
pip install regulog-integrations[langchain]
pip install regulog-integrations[langgraph]
pip install regulog-integrations[crewai]
pip install regulog-integrations[autogen]
pip install regulog-integrations[claude]      # Claude Agent SDK
pip install regulog-integrations[all]         # everything above
```

The base install only pulls `regulog-core` and `regulog-search`. Importing `regulog_integrations` always works, and individual submodules surface only when their extras are present.

## Quick start

### LangChain

```python
from regulog_integrations.langchain import (
    RegulogComplianceTool,
    RegulogRegulationRetriever,
    RegulogComplianceChain,
)

tool = RegulogComplianceTool()
result = await tool.run(
    scenario="I want to invest in Bitcoin",
    client_profile={"knowledge_score": 2, "is_retail": True},
)
```

### LangGraph

```python
from regulog_integrations.langgraph import build_compliance_graph

graph = build_compliance_graph()
final = await graph.ainvoke({
    "user_input": "I want to invest in Bitcoin",
    "client_profile": {"knowledge_score": 2, "is_retail": True},
    "regulations": [],
    "compliance_result": {},
    "response": "",
})
print(final["response"])
```

### CrewAI

```python
from regulog_integrations.crewai import ComplianceCrew

crew = ComplianceCrew()
result = crew.kickoff(inputs={"scenario": "Bitcoin investment"})
```

### AutoGen

```python
from autogen import ConversableAgent
from regulog_integrations.autogen import register_compliance_tools

agent = ConversableAgent(name="advisor", llm_config={...})
register_compliance_tools(agent)
```

### Claude Agent SDK

```python
from regulog_integrations import RegulogAgentOptions
from claude_agent_sdk import query

options = RegulogAgentOptions().to_sdk_options()
async for message in query(prompt="Is this Bitcoin investment compliant?", options=options):
    print(message)
```

## What's in scope vs out of scope

**In scope (`regulog-integrations`):**
- `regulog_integrations.base` — `BaseRegulogTool`, `BaseRegulogAgent`, `FrameworkAdapter` ABCs.
- `regulog_integrations.langchain` — `RegulogComplianceTool`, `RegulogRegulationRetriever`, `RegulogDatalogExecutor`, `RegulogComplianceChain`.
- `regulog_integrations.langgraph` — `ComplianceGraphBuilder`, `ComplianceState`, `build_compliance_graph`.
- `regulog_integrations.crewai` — `ComplianceAgent`, `RegulationSearchTask`, `ComplianceVerifyTask`, `ComplianceCrew`.
- `regulog_integrations.autogen` — `register_compliance_tools`, `RegulogComplianceAssistant`.
- `regulog_integrations.claude_sdk` — `regulog_tool` decorator, `RegulogMcpServer`.
- `regulog_integrations.agent_sdk_config` — `RegulogAgentOptions` for the Claude Agent SDK preset.

**Out of scope** — install the relevant sibling package:
- Verification kernel (`ComplianceVerifier`, proof types) → [`regulog-core`](../regulog-core/)
- Two-level regulation search → [`regulog-search`](../regulog-search/)
- Soufflé / Squirrel concrete engines → `regulog-runtime`
- LLM-driven rule synthesis → `regulog-llm`
- PDF ingestion + agent pipeline → `regulog-pipeline`
- Production HTTP service → `regulog-server`
- Unified CLI → `regulog-cli`

## License

Dual-licensed under MIT or Apache 2.0 — your choice.
