# Claude Agent SDK

> Expose regulog as MCP tools for the [Claude Agent SDK](https://docs.claude.com/en/api/agent-sdk), with a pre-configured options preset that bundles the four regulog skills.

This is the deepest integration in the regulog package — the Claude Agent SDK is the path Anthropic recommends for production agent applications, and regulog ships both the tool surface and the skill bundles needed for a turnkey regulatory advisor.

---

## Install

The `claude_agent_sdk` package is bundled with regulog's core dependencies — no extra install needed for the adapter to import. To run an actual agent, install the SDK alongside your provider credentials:

```bash
pip install regulog                       # adapter is bundled
# claude_agent_sdk + provider creds set per Anthropic SDK docs
```

Source: [`regulog/integrations/claude_sdk.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/claude_sdk.py), [`regulog/agent_sdk/config.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/agent_sdk_config.py), and the four skill packs in [`.claude/skills/`](https://github.com/esploro-group/regulog/tree/main/.claude/skills).

---

## Quick example

```python
import asyncio
from regulog_search import ZVectorSearchTool
from regulog_core import ComplianceVerifier
from regulog_integrations.claude_sdk import RegulogMcpServer
from regulog_integrations.agent_sdk_config import RegulogAgentOptions

search = ZVectorSearchTool(); search.load_regulations(open_regulations_json())
verifier = ComplianceVerifier(search_tool=search)

server = RegulogMcpServer(search_tool=search, verifier=verifier)
tools = server.get_tools()       # {regulation_search, compliance_verify, grounded_response}

# Direct invocation (e.g. from a Claude Code skill or test):
result = asyncio.run(tools["compliance_verify"](
    scenario="I want to invest £50,000 in Bitcoin",
    client_profile={"knowledge_score": 2, "is_retail": True},
))
print(result["compliant"], result["proof_id"])

# Use the preset options for a full Claude Agent SDK session:
options = RegulogAgentOptions.for_demo().to_sdk_options()
# from claude_agent_sdk import query
# async for msg in query(prompt="...", options=options): ...
```

Runnable end-to-end as [`examples/claude_sdk_advisor.ipynb`](https://github.com/esploro-group/regulog/blob/main/examples/claude_sdk_advisor.ipynb).

---

## API reference

### `RegulogMcpServer`

A lightweight MCP-compatible tool registry. Three async tools are registered automatically:

| Tool | Signature | Returns |
| --- | --- | --- |
| `regulation_search` | `(query: str, top_k: int = 5)` | `list[dict]` |
| `compliance_verify` | `(scenario: str, client_profile: dict)` | `dict` |
| `grounded_response` | `(compliance_result: dict)` | `str` |

```python
server = RegulogMcpServer(search_tool=..., verifier=...)
tools = server.get_tools()           # returns a copy of the registry
```

Each callable carries `_is_regulog_tool = True` (the `@regulog_tool` marker) so external code can filter for regulog tools.

The implementation is intentionally minimal: tools are pure async callables you can invoke directly, register with an MCP transport, or expose via Anthropic's tool-use API. No transport is started by `RegulogMcpServer` — wiring it to an actual MCP server is the caller's choice (typically through `claude_agent_sdk`'s tool-registration helpers).

### `regulog_tool` decorator

Marks a function as a regulog tool:

```python
from regulog_integrations.claude_sdk import regulog_tool

@regulog_tool
async def my_custom_tool(x: int) -> int:
    return x + 1

assert my_custom_tool._is_regulog_tool is True
```

Combine with the Claude Agent SDK's `@tool` decorator when wiring into an MCP server.

### `RegulogAgentOptions`

Pre-configured wrapper around `claude_agent_sdk.ClaudeAgentOptions`:

```python
RegulogAgentOptions(
    system_prompt: str | None = None,             # default: regulatory advisor prompt
    model: str | None = None,                     # default: $OLLAMA_MODEL or "llama3.3:latest"
    max_turns: int | None = None,                 # default: 50 (20 with for_demo)
    session_id: str | None = None,
    cwd: Path | None = None,
    skills: list[str] | None = None,              # default: the four regulog skills below
    extra_env: dict[str, str] | None = None,
)
```

Constants:

- `DEFAULT_SYSTEM_PROMPT` — instructs the agent to retrieve regulations, generate a formal proof, execute it, and ground the response in proof elements before answering.
- `for_demo(**kwargs)` — class-method preset with `max_turns=20`.

Conversion: `options.to_sdk_options()` returns a `ClaudeAgentOptions` ready to pass to `claude_agent_sdk.query(...)`.

The default `skills` list pulls in the four bundled skill packs:

| Skill | Purpose |
| --- | --- |
| `regulation-retriever` | Semantic search over regulations using `ZVectorSearchTool` |
| `compliance-proof-generator` | LLM-driven generation of Datalog + Squirrel proof code for a scenario |
| `proof-executor` | Run generated proof code through both engines and compare for consensus |
| `response-grounding` | Format a final response that ties every claim to a proof element or regulation ID |

These skills live in `.claude/skills/` in the regulog repo; install them into a project's Claude Code workspace to make them available to the agent.

---

## Patterns and recipes

### Run a Claude Agent SDK session with regulog skills

```python
import asyncio
from claude_agent_sdk import query
from regulog_integrations.agent_sdk_config import RegulogAgentOptions

options = RegulogAgentOptions.for_demo()
sdk_options = options.to_sdk_options()

async def run():
    async for message in query(
        prompt="Can my client invest £50k in Bitcoin? Knowledge score 2, retail.",
        options=sdk_options,
    ):
        print(message)

asyncio.run(run())
```

The agent will use the four regulog skills in sequence: retrieve → generate proof → execute → ground.

### Use the MCP server inside Claude Code

Register the tools as an MCP server in your Claude Code workspace. The simplest approach is to run a small wrapper script that exposes `RegulogMcpServer.get_tools()` over MCP's stdio transport — see [`examples/claude_sdk_advisor.ipynb`](https://github.com/esploro-group/regulog/blob/main/examples/claude_sdk_advisor.ipynb) for the runnable pattern.

### Override the system prompt for a domain

```python
options = RegulogAgentOptions(
    system_prompt="You are a compliance assistant for a UK retail investment platform...",
    skills=["regulation-retriever", "compliance-proof-generator", "proof-executor"],
    max_turns=10,
)
```

Drop `response-grounding` from the skill list when the agent's downstream output is consumed by another system rather than displayed to a human.

---

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ImportError: claude_agent_sdk` | SDK not installed. | `pip install claude-agent-sdk` (provider credentials configured per Anthropic docs). |
| `RegulogMcpServer().get_tools()` is empty | You subclassed and overrode `_register_tools` without calling super. | Either call `super()._register_tools()` or re-register the three tools manually. |
| Skills not picked up by the agent | `.claude/skills/` not present in the project's CWD. | Run from the regulog repo root, or copy the skill packs into your project's `.claude/skills/`. |
| `for_demo` returns `max_turns=20` but I need more | It's a preset; pass `max_turns=` explicitly to `RegulogAgentOptions(...)` or `for_demo(max_turns=...)`. | — |

---

## Tests

```bash
pytest tests/integration/test_claude_sdk_adapter_integration.py -v
```

The integration test covers seven cases: tool surface (set membership, `_is_regulog_tool` markers, async-callable check), tool execution (search returns loaded regs, verify flags novice crypto, grounded response cites the proof ID), and `RegulogAgentOptions.for_demo` correctness (skills, max-turns, prompt, round-trip to `ClaudeAgentOptions`).

---

## Reading next

- [Architecture → Overview](../architecture/overview.md) — where the SDK adapter fits.
- [Architecture → Extending regulog](../architecture/extending-regulog.md) — adding new MCP tools to the registry.
- Source: [`integrations/claude_sdk.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/claude_sdk.py), [`agent_sdk/config.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/agent_sdk_config.py), [`.claude/skills/`](https://github.com/esploro-group/regulog/tree/main/.claude/skills).
