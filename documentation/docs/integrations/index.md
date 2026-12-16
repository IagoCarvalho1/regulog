# Integrations Overview

regulog ships first-class adapters for the five most common Python agent frameworks. Pick the framework you already use; regulog slots in as a tool, a graph node, an MCP function, or whatever your framework's primitive happens to be.

| Framework | Install | Best for | Adapter doc |
| --- | --- | --- | --- |
| **LangChain** | `pip install "regulog[langchain]"` | Tool-using agents, retrieval-augmented chains, callback-driven monitoring | [LangChain →](langchain.md) |
| **LangGraph** | `pip install "regulog[langgraph]"` | Stateful multi-step workflows, audit-tracked agent supervision | [LangGraph →](langgraph.md) |
| **CrewAI** | `pip install "regulog[crewai]"` | Multi-agent crews with explicit role separation | [CrewAI →](crewai.md) |
| **AutoGen** | `pip install "regulog[autogen]"` | Function-calling assistants, multi-turn agent conversations | [AutoGen →](autogen.md) |
| **Claude Agent SDK** | bundled | Claude Code skills, MCP-protocol tooling, Anthropic-native flows | [Claude Agent SDK →](claude-sdk.md) |

---

## When to use which

The right adapter is dictated by the framework your team already runs in production, not by feature comparison. regulog exposes the same verification behaviour through every adapter — the choice is purely about ergonomics.

| If you have… | Use… |
| --- | --- |
| Already-deployed LangChain chains and want to add a verification step | **LangChain** |
| A workflow that's naturally a state machine (retrieve → verify → respond → escalate) | **LangGraph** |
| Multiple agents with distinct roles (researcher, verifier, advisor) | **CrewAI** |
| An OpenAI-style assistant with `register_function` already in place | **AutoGen** |
| A Claude Code skill / Claude Agent SDK pipeline | **Claude Agent SDK** |

If you're starting fresh and have no framework yet, you don't need one. Use [`ComplianceVerifier`](../user-guide/compliance-verification.md) directly — that's the cleanest, fastest, and most testable path.

---

## What every adapter exposes

All five adapters surface the same three regulog capabilities, just in framework-native shapes:

| Capability | What it does | Underlying call |
| --- | --- | --- |
| **Regulation search** | Retrieves the top-K regulations for a query | `ZVectorSearchTool.search()` |
| **Compliance verification** | Returns `{compliant, violations, regulations_cited, proof_id}` for a (scenario, profile) | `ComplianceVerifier.verify()` |
| **Response formatting** | Turns a verification result into a client-facing string with proof citations | adapter-local formatter |

The output dict shape is identical across adapters:

```json
{
  "compliant": false,
  "violations": [{"predicate": "violation_crypto", "args": ["CLIENT"], "message": "..."}],
  "regulations_cited": ["COBS_22_2_1R", "COBS_10_2_1R"],
  "proof_id": "REGULOG-20260429-153022-7a8b9c"
}
```

This means you can swap adapters without changing downstream code that consumes verification results.

---

## What every adapter does *not* do

By design, no adapter:

- Calls an LLM during verification — the verification path is deterministic.
- Owns the regulation set — adapters accept a pre-built `ZVectorSearchTool` or `ComplianceVerifier` so you control retrieval.
- Caches results — caching is a deployment concern, not an adapter concern.
- Handles authentication or rate limiting — that's the surrounding framework's job.

These are intentional non-features. If you find yourself wanting one of them inside the adapter, build it as a wrapper *around* the adapter, not inside it.

---

## Test coverage

Every adapter has both a unit test (mocked, fast) and an integration test (real framework runtime, real verifier, real Datalog backend). Both are runnable without API credentials — the CrewAI integration test injects a stub `BaseLLM`.

| Adapter | Unit | Integration |
| --- | --- | --- |
| LangChain | [`packages/regulog-integrations/tests/test_langchain_adapter.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/tests/test_langchain_adapter.py) | [`tests/integration/test_langchain_adapter_integration.py`](https://github.com/esploro-group/regulog/blob/main/tests/integration/test_langchain_adapter_integration.py) |
| LangGraph | [`packages/regulog-integrations/tests/test_langgraph_adapter.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/tests/test_langgraph_adapter.py) | [`tests/integration/test_langgraph_adapter_integration.py`](https://github.com/esploro-group/regulog/blob/main/tests/integration/test_langgraph_adapter_integration.py) |
| CrewAI | [`packages/regulog-integrations/tests/test_crewai_adapter.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/tests/test_crewai_adapter.py) | [`tests/integration/test_crewai_adapter_integration.py`](https://github.com/esploro-group/regulog/blob/main/tests/integration/test_crewai_adapter_integration.py) |
| AutoGen | [`packages/regulog-integrations/tests/test_autogen_adapter.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/tests/test_autogen_adapter.py) | [`tests/integration/test_autogen_adapter_integration.py`](https://github.com/esploro-group/regulog/blob/main/tests/integration/test_autogen_adapter_integration.py) |
| Claude Agent SDK | (see integration) | [`tests/integration/test_claude_sdk_adapter_integration.py`](https://github.com/esploro-group/regulog/blob/main/tests/integration/test_claude_sdk_adapter_integration.py) |

```bash
pytest tests/unit/ -v                                            # all adapter unit tests
pytest tests/integration/ -v -m integration                      # all adapter integration tests
pytest tests/integration/test_langchain_adapter_integration.py   # one suite
```

Tests for adapters whose framework isn't installed skip cleanly via `pytest.importorskip` — the same suite passes locally with whatever subset of `[langchain,langgraph,crewai,autogen]` you have installed.

---

## Adding a new adapter

If your team uses a framework regulog doesn't yet ship for, see [Architecture → Extending regulog](../architecture/extending-regulog.md#1-add-a-framework-adapter) for the contract and reference implementation.
