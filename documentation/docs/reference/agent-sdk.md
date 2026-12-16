# Agent SDK Configuration

> `RegulogAgentOptions` builds a `claude_agent_sdk.ClaudeAgentOptions` with the regulog system prompt and skills, and optionally regulog's MCP server and `PreToolUse` guard.

Source: [`regulog_integrations/agent_sdk_config.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/agent_sdk_config.py). For the guard and the MCP server see [Integrations → Claude Agent SDK](../integrations/claude-sdk.md).

The snippets on this page are executed by `tests/test_docs.py`.

---

## `RegulogAgentOptions`

| Argument | Default | Becomes |
| --- | --- | --- |
| `system_prompt` | `DEFAULT_SYSTEM_PROMPT` | `system_prompt`: retrieve → prove → execute → ground, citing regulation and proof IDs. |
| `model` | `None` | `model`; `None` means the Claude Code default. |
| `max_turns` | `50` (`20` from `for_demo`) | `max_turns` |
| `session_id` | `None` | `session_id` |
| `cwd` | `Path.cwd()` | `cwd`: where Claude Code looks for `.claude/skills/`. |
| `skills` | `DEFAULT_SKILLS` | `skills`: the skills enabled in the session. |
| `extra_env` | `{}` | `env`. Nothing from your environment is forwarded unless you put it here. |
| `permission_mode` | `None` | `permission_mode`; `None` means the CLI default. |
| `mcp_server` | `None` | A `RegulogMcpServer`: mounted in `mcp_servers` under its name, its tools put in `allowed_tools`. |
| `guard` | `None` | A `RegulogToolGuard`: installed as `hooks={"PreToolUse": [...]}`. |

`to_sdk_options()` also sets `setting_sources=["project"]`. It does not resume an earlier conversation (`continue_conversation` keeps the SDK default, `False`).

```python
from regulog_integrations.agent_sdk_config import RegulogAgentOptions

options = RegulogAgentOptions().to_sdk_options()
print(options.model, options.max_turns, options.skills)

print(RegulogAgentOptions.DEFAULT_SKILLS)
# ['regulation-retriever', 'compliance-proof-generator', 'proof-executor', 'response-grounding']
```

Each skill ships in `.claude/skills/<name>/` in the regulog repo; copy them into a project to make them available to the agent.

### `for_demo(**kwargs)`

The same, with `max_turns=20` unless you pass one:

```python
demo = RegulogAgentOptions.for_demo()
short = RegulogAgentOptions.for_demo(max_turns=10)
print(demo.max_turns, short.max_turns)
```

---

## Recipes

### Pick the model and a subset of skills

```python
options = RegulogAgentOptions(
    model="claude-sonnet-4-6",
    skills=["regulation-retriever", "compliance-proof-generator", "proof-executor"],
)
```

Drop `response-grounding` when the agent's output is consumed by another system rather than read by a person.

### Prepend domain instructions

```python
options = RegulogAgentOptions(
    system_prompt=(
        "You are a compliance assistant for a UK retail investment platform.\n\n"
        + RegulogAgentOptions.DEFAULT_SYSTEM_PROMPT
    ),
)
```

### Another Anthropic-compatible endpoint

Claude Code reads its endpoint and credentials from the environment, so pass them in `extra_env`:

```python
import os

options = RegulogAgentOptions(
    model="my-model",
    extra_env={
        "ANTHROPIC_BASE_URL": os.environ.get("MY_ENDPOINT", "http://localhost:11434"),
        "ANTHROPIC_AUTH_TOKEN": os.environ.get("MY_ENDPOINT_TOKEN", ""),
    },
)
```

This path is not covered by regulog's tests.

---

## Reading next

- [Integrations → Claude Agent SDK](../integrations/claude-sdk.md).
- [Architecture → Overview](../architecture/overview.md).
