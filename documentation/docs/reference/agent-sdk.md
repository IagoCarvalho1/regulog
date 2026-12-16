# Agent SDK Configuration

> The `RegulogAgentOptions` preset wraps `claude_agent_sdk.ClaudeAgentOptions` with regulatory-advisor defaults: a tuned system prompt, the four regulog skills, and an Ollama-Cloud-friendly model fallback.

Source: [`regulog/agent_sdk/config.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/agent_sdk_config.py).

For the integration story (MCP server, tool registry, runnable demo) see [Integrations → Claude Agent SDK](../integrations/claude-sdk.md).

---

## `RegulogAgentOptions`

```python
class RegulogAgentOptions:
    def __init__(
        self,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_turns: Optional[int] = None,
        session_id: Optional[str] = None,
        cwd: Optional[Path] = None,
        skills: Optional[list] = None,
        extra_env: Optional[Dict[str, str]] = None,
    ): ...
```

### Field defaults

| Field | Default | Source / behaviour |
| --- | --- | --- |
| `system_prompt` | `DEFAULT_SYSTEM_PROMPT` | A regulatory-advisor prompt that mandates "retrieve → generate proof → execute → ground" before any answer. |
| `model` | `os.getenv("OLLAMA_MODEL", "llama3.3:latest")` | Defaults to local Ollama for development. Set `OLLAMA_MODEL` or pass explicitly for production. |
| `max_turns` | `50` (`20` from `for_demo`) | Conversation cap. |
| `session_id` | `None` | Stable across calls if you supply one. |
| `cwd` | `Path.cwd()` | Determines where Claude Code looks for `.claude/skills/`. |
| `skills` | The four regulog skills below | Passed through to the SDK as the project's enabled skill list. |
| `extra_env` | `{}` | Merged with `OLLAMA_MODEL` (and `OLLAMA_API_KEY` if set) before being passed to the SDK. |

### Default skill list

```python
DEFAULT_SKILLS = [
    "regulation-retriever",
    "compliance-proof-generator",
    "proof-executor",
    "response-grounding",
]
```

Each skill ships in `.claude/skills/<name>/` in the regulog repo. Install them into a project workspace to make them available to the agent. See [Integrations → Claude Agent SDK](../integrations/claude-sdk.md) for the skill table.

### `to_sdk_options()`

Converts to a real `ClaudeAgentOptions` ready for `claude_agent_sdk.query`:

```python
sdk_options = RegulogAgentOptions().to_sdk_options()
# Equivalent to constructing ClaudeAgentOptions(...) with these defaults applied
```

Notable settings injected by the conversion:

- `setting_sources=["project"]` — picks up the project's `.claude/settings.json`.
- `permission_mode="acceptEdits"` — allow the agent to edit files (Claude Code default).
- `continue_conversation=True` — pick up where the last session left off when `session_id` is given.
- `env` — populated with `OLLAMA_MODEL` and (if present) `OLLAMA_API_KEY` so Ollama Cloud works out of the box.

### `for_demo(**kwargs)`

Class-method preset that instantiates with `max_turns=20` plus any explicit overrides:

```python
options = RegulogAgentOptions.for_demo()
# or
options = RegulogAgentOptions.for_demo(model="llama3.1:70b", max_turns=10)
```

Used by [`examples/claude_sdk_advisor.ipynb`](https://github.com/esploro-group/regulog/blob/main/examples/claude_sdk_advisor.ipynb).

---

## Recipes

### Override the model only

```python
options = RegulogAgentOptions(model="claude-sonnet-4-6")
```

The default skills, prompt, and turn cap are preserved.

### Use a subset of skills

```python
options = RegulogAgentOptions(skills=[
    "regulation-retriever",
    "compliance-proof-generator",
    "proof-executor",
    # response-grounding dropped — your application will format the response itself
])
```

Drop `response-grounding` when the agent's output is consumed by another system rather than displayed to a human.

### Prepend domain-specific instructions

```python
options = RegulogAgentOptions(
    system_prompt=(
        "You are a compliance assistant for a UK retail investment platform.\n\n"
        + RegulogAgentOptions.DEFAULT_SYSTEM_PROMPT
    ),
)
```

The default prompt remains as the operating procedure; the prefix narrows the domain.

### Production environment

```python
options = RegulogAgentOptions(
    model=os.environ["MODEL_ID"],
    extra_env={
        "ANTHROPIC_API_KEY": os.environ["ANTHROPIC_API_KEY"],
        "REGULOG_REGULATION_INDEX": "/srv/regulog/indexes/fca_2026q1",
    },
)
```

`extra_env` is merged into the SDK's environment before each agent call — useful for credentials and runtime config that should not be committed.

---

## Reading next

- [Integrations → Claude Agent SDK](../integrations/claude-sdk.md) — the full integration story.
- [Architecture → Overview](../architecture/overview.md).
- Source: [`agent_sdk/config.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/agent_sdk_config.py), [`integrations/claude_sdk.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/claude_sdk.py).
