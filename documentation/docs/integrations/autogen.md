# AutoGen

> Register regulog capabilities as functions on any AutoGen `ConversableAgent`. Compatible with the legacy `pyautogen 0.2.x` API.

---

## Install

```bash
pip install "regulog[autogen]"
```

This pulls `pyautogen>=0.2.0`. The adapter targets the legacy `from autogen import ConversableAgent, AssistantAgent` namespace; modern `autogen-agentchat` (1.x) is a separate project with a different API and is **not** supported by this adapter — open an issue if you need that.

Source: [`regulog/integrations/autogen.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/autogen.py).

---

## Quick example

```python
from autogen import ConversableAgent
from regulog_search import ZVectorSearchTool
from regulog_core import ComplianceVerifier
from regulog_integrations.autogen import register_compliance_tools

search = ZVectorSearchTool(); search.load_regulations(open_regulations_json())
verifier = ComplianceVerifier(search_tool=search)

agent = ConversableAgent(
    name="advisor",
    llm_config=False,                 # set to a real OpenAI/Azure config in production
    code_execution_config=False,
    human_input_mode="NEVER",
)
register_compliance_tools(agent, search_tool=search, verifier=verifier)

# Tools are now in agent.function_map and can be called directly:
result = agent.function_map["verify_compliance"](
    scenario="I want to invest £50,000 in Bitcoin",
    client_profile={"knowledge_score": 2, "is_retail": True},
)
print(result["compliant"], result["proof_id"])
```

---

## API reference

### `register_compliance_tools(agent, search_tool=None, verifier=None)`

Registers three regulog functions on an existing AutoGen agent's `function_map`.

| Function | Signature | Returns |
| --- | --- | --- |
| `search_regulations` | `(query: str, top_k: int = 5)` | `list[dict]` of regulations |
| `verify_compliance` | `(scenario: str, client_profile: dict)` | `dict` (compliant, violations, regulations_cited, proof_id) |
| `format_response` | `(compliance_result: dict)` | `str` (client-facing text) |

After registration, `agent.function_map` contains all three names; AutoGen's tool-call dispatch picks them up automatically when the LLM emits a function call.

The search and verify functions wrap their async regulog counterparts in `asyncio.run(...)`, so the agent's tool dispatcher (which is sync) sees synchronous functions.

### `RegulogComplianceAssistant`

Pre-configured `AssistantAgent` with the regulog system message and the three tools already registered:

```python
RegulogComplianceAssistant(
    name: str = "regulog_compliance_assistant",
    llm_config: dict | None = None,
)
```

`llm_config=None` defaults to `False` (no LLM) so the assistant constructs cleanly in tests. For production, pass an OpenAI-style config:

```python
assistant = RegulogComplianceAssistant(llm_config={
    "config_list": [{"model": "gpt-4o-mini", "api_key": os.environ["OPENAI_API_KEY"]}],
})
```

Access the underlying agent via `assistant.agent`.

The system message instructs the agent to call `search_regulations` then `verify_compliance` then `format_response` in sequence, and to cite regulation IDs and proof IDs in every response.

---

## Patterns and recipes

### Two-agent conversation with verification gate

```python
from autogen import ConversableAgent
from regulog_integrations.autogen import register_compliance_tools

advisor = ConversableAgent(name="advisor", llm_config=advisor_llm_config, ...)
register_compliance_tools(advisor)

human = ConversableAgent(name="user", human_input_mode="ALWAYS", llm_config=False)

human.initiate_chat(advisor, message="Can my client invest £50k in Bitcoin?")
```

The advisor will call regulog tools as needed and produce a regulation-cited verdict.

### Custom function names

If you want to expose only the verification tool, or rename the functions, register them yourself:

```python
def my_verify(scenario, client_profile):
    return verify_compliance(scenario, client_profile)  # closure over your own regulog components

agent.register_function(function_map={"check_compliance": my_verify})
```

### Direct invocation in tests

The functions are plain Python — call them through the `function_map` to test regulog integration without involving an LLM:

```python
agent = ConversableAgent(name="t", llm_config=False, code_execution_config=False, human_input_mode="NEVER")
register_compliance_tools(agent, search_tool=search, verifier=verifier)
assert "verify_compliance" in agent.function_map

out = agent.function_map["verify_compliance"](scenario=..., client_profile=...)
assert out["compliant"] is False
```

---

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ImportError: AutoGen is not installed` | Extra not installed, or only `autogen-agentchat` (1.x) installed. | `pip install "regulog[autogen]"` (which installs `pyautogen<0.3`). |
| `ValueError: When using OpenAI or Azure OpenAI endpoints, specify a non-empty 'model'` when constructing `RegulogComplianceAssistant()` with no args | AutoGen 0.2.x rejects an empty `llm_config={}`. The adapter passes `False` by default to avoid this. If you see it, you've explicitly passed `llm_config={}`. | Either pass a real config or `llm_config=False`. |
| Function calls fire but return raw dicts instead of formatted text | The LLM didn't call `format_response` after `verify_compliance`. | Reinforce the system message, or call `format_response(verify_result)` directly in your post-processing. |

---

## Tests

```bash
pytest packages/regulog-integrations/tests/test_autogen_adapter.py -v
pytest tests/integration/test_autogen_adapter_integration.py -v
```

The integration test (`tests/integration/test_autogen_adapter_integration.py`) builds a real `ConversableAgent` (no LLM), registers the regulog tools, and calls each function directly through `agent.function_map` against the real verifier — proving both the registration mechanism and the underlying regulog path. Five assertions across `search_regulations`, `verify_compliance` (two scenarios), and `format_response`.

---

## Reading next

- [Architecture → Extending regulog](../architecture/extending-regulog.md) — adapter contract.
- [Components → RegulogEngine](../components/regulog-engine.md) — the underlying engine.
