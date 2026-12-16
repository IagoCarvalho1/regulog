# CrewAI

> A pre-built `Crew` with one compliance agent and two tasks (search → verify), driven by whatever LLM you provide.

---

## Install

```bash
pip install "regulog[crewai]"
```

Source: [`regulog/integrations/crewai.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/crewai.py).

CrewAI requires an LLM. For development and testing, inject a stub `BaseLLM` (see [Tests](#tests) below). For production, use a `crewai.LLM` configured for your provider.

---

## Quick example

```python
from crewai import LLM
from regulog_search import ZVectorSearchTool
from regulog_core import ComplianceVerifier
from regulog_integrations.crewai import ComplianceCrew

search = ZVectorSearchTool()
search.load_regulations(open_regulations_json())
verifier = ComplianceVerifier(search_tool=search)

crew = ComplianceCrew(
    search_tool=search,
    verifier=verifier,
    llm=LLM(model="gpt-4o-mini"),
)
result = crew.kickoff(inputs={
    "scenario": "I want to invest £50,000 in Bitcoin",
    "client_profile": {"knowledge_score": 2, "is_retail": True},
})
print(result)
```

---

## API reference

The adapter exposes four classes. All wrap real CrewAI primitives — `crew.crew`, `agent.agent`, `task.task` give you the underlying CrewAI objects when you need them.

### `ComplianceAgent`

Pre-configured `crewai.Agent` for regulatory compliance.

```python
ComplianceAgent(
    role: str | None = None,                # default: "Regulatory Compliance Advisor"
    goal: str | None = None,                # default: ensure mathematically proven compliance
    backstory: str | None = None,           # default: senior FCA-trained officer
    llm: Any | None = None,                 # required for kickoff
    tools: list[Any] | None = None,
)
```

Access the underlying agent via `wrapper.agent` (a `crewai.Agent` instance). The defaults are tuned to encourage citation of regulation IDs in every response.

### `RegulationSearchTask`

A `crewai.Task` that retrieves regulations using regulog's search tool.

```python
RegulationSearchTask(
    search_tool: ZVectorSearchTool | None = None,
    agent: crewai.Agent | None = None,
)
```

Underlying task is at `wrapper.task`. The task's `description` instructs the agent to call regulog's search and return the top-5 regulations; the LLM is responsible for actually invoking the search-tool function.

### `ComplianceVerifyTask`

A `crewai.Task` that runs Datalog compliance verification.

```python
ComplianceVerifyTask(
    verifier: ComplianceVerifier | None = None,
    agent: crewai.Agent | None = None,
)
```

The task's expected output is `compliant (bool), violations (list), proof_id (str)`. As above, the LLM agent is responsible for orchestrating the verifier call.

### `ComplianceCrew`

The full pre-built crew: one agent, two tasks (search then verify).

```python
ComplianceCrew(
    search_tool: ZVectorSearchTool | None = None,
    verifier: ComplianceVerifier | None = None,
    llm: Any | None = None,
)
```

Accessors:

- `crew.crew` — the underlying `crewai.Crew`.
- `crew.compliance_agent` — the `ComplianceAgent` wrapper (agent + role + LLM).
- `crew.search_task`, `crew.verify_task` — the two `Task` wrappers.

`crew.kickoff(inputs={...})` invokes `crewai.Crew.kickoff` and returns CrewAI's `CrewOutput`.

---

## Patterns and recipes

### Multi-agent crew with delegation

`ComplianceCrew` defaults to a single agent for both tasks. To split (e.g. one agent retrieves, a second verifies and reports):

```python
from crewai import Crew
from regulog_integrations.crewai import ComplianceAgent, RegulationSearchTask, ComplianceVerifyTask

retriever = ComplianceAgent(role="Regulation Researcher", llm=my_llm)
verifier  = ComplianceAgent(role="Senior Compliance Officer", llm=my_llm)

search_task = RegulationSearchTask(search_tool=search, agent=retriever.agent)
verify_task = ComplianceVerifyTask(verifier=verifier_obj, agent=verifier.agent)

crew = Crew(agents=[retriever.agent, verifier.agent],
            tasks=[search_task.task, verify_task.task],
            verbose=True)
crew.kickoff(inputs={...})
```

### Use regulog inside a larger crew

`ComplianceCrew` doesn't have to be the whole crew. Add its tasks to an existing crew:

```python
parent_crew = Crew(
    agents=[advisor_agent, ComplianceAgent().agent],
    tasks=[advise_task.task, RegulationSearchTask(...).task, ComplianceVerifyTask(...).task],
    verbose=True,
)
```

The compliance tasks act as a verification gate inside a larger workflow.

### Inject a stub LLM in tests

CrewAI's `BaseLLM` is `abstract` with one method (`call`); a stub is a few lines:

```python
from crewai import BaseLLM

class StubLLM(BaseLLM):
    def __init__(self, **kwargs):
        super().__init__(model="stub", provider="stub", **kwargs)
    def call(self, messages, tools=None, callbacks=None,
             available_functions=None, from_task=None, from_agent=None, response_model=None):
        return "Final answer: COBS_22_2_1R cited; verdict NON-COMPLIANT for novice retail crypto."

crew = ComplianceCrew(llm=StubLLM())
crew.kickoff(inputs={...})
```

---

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ImportError: CrewAI is not installed` | Extra not installed. | `pip install "regulog[crewai]"` |
| `kickoff` raises authentication errors | No LLM provided / `LLM` requires API credentials. | Pass `llm=LLM(model=..., api_key=...)` or a stub for tests. |
| Crew runs but never calls search/verify | LLM did not understand the task descriptions. | Use a more capable model, or expand the task `description` strings to be more directive. |
| Agent role override has no effect | CrewAI version drift — older versions ignore unknown kwargs. | Pin to `crewai>=0.30` and verify with `crewai.__version__`. |

---

## Tests

```bash
pytest packages/regulog-integrations/tests/test_crewai_adapter.py -v
pytest tests/integration/test_crewai_adapter_integration.py -v
```

The integration test injects a `_RecordingStubLLM` (a real `BaseLLM` subclass that records every call) and runs `crew.kickoff` end-to-end. It asserts both the structural wiring (agent uses the stub LLM, tasks attach to the agent) and the runtime behaviour (`stub_llm.calls` is non-empty after kickoff, proving the executor actually drove the LLM).

---

## Reading next

- [Components → Agent Framework](../components/agent-framework.md) — regulog's own multi-agent pipeline.
- [Architecture → Extending regulog](../architecture/extending-regulog.md#1-add-a-framework-adapter) — adapter contract.
