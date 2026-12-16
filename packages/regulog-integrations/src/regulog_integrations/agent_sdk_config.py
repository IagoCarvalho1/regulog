"""Claude Agent SDK options preset for regulog.

:class:`RegulogAgentOptions` builds a ``claude_agent_sdk.ClaudeAgentOptions``
with the regulog system prompt and skills, and optionally regulog's in-process
MCP server and a ``PreToolUse`` compliance guard.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from claude_agent_sdk import ClaudeAgentOptions


class RegulogAgentOptions:
    """Pre-configured agent options for a regulog regulatory adviser.

    Usage::

        options = RegulogAgentOptions(mcp_server=RegulogMcpServer(regulations=rules))
        async for message in query(prompt="...", options=options.to_sdk_options()):
            print(message)

    ``model=None`` uses the Claude Code default model. To use another
    Anthropic-compatible endpoint, pass its settings in ``extra_env`` (for
    example ``ANTHROPIC_BASE_URL``).
    """

    DEFAULT_SYSTEM_PROMPT = """You are a regulatory-aligned investment advisor.
You only make recommendations that are mathematically proven to be compliant.
You cite specific regulations in every response.

You have access to tools for:
- Retrieving relevant financial regulations
- Generating formal compliance proofs
- Executing proofs to verify compliance
- Grounding responses in proof elements

Before making any recommendation:
1. Retrieve relevant regulations for the scenario
2. Generate a formal compliance proof
3. Execute the proof to verify compliance
4. Ground your response in the proof results

Always cite regulation IDs (e.g., PRIN_2A_4_1R, COBS_10_2_1R).
Always include the proof ID in your response.
"""

    DEFAULT_SKILLS = [
        "regulation-retriever",
        "compliance-proof-generator",
        "proof-executor",
        "response-grounding",
    ]

    def __init__(
        self,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_turns: Optional[int] = None,
        session_id: Optional[str] = None,
        cwd: Optional[Path] = None,
        skills: Optional[List[str]] = None,
        extra_env: Optional[Dict[str, str]] = None,
        permission_mode: Optional[str] = None,
        mcp_server: Optional[Any] = None,
        guard: Optional[Any] = None,
    ):
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT
        self.model = model
        self.max_turns = max_turns or 50
        self.session_id = session_id
        self.cwd = cwd or Path.cwd()
        self.skills = list(self.DEFAULT_SKILLS) if skills is None else skills
        self.extra_env = extra_env or {}
        self.permission_mode = permission_mode
        self.mcp_server = mcp_server
        self.guard = guard

    def to_sdk_options(self) -> ClaudeAgentOptions:
        """Convert to ``ClaudeAgentOptions`` for ``query()`` or ``ClaudeSDKClient``.

        ``mcp_server`` (a ``RegulogMcpServer``) is mounted under its name and
        its tools are allowed; ``guard`` (a ``RegulogToolGuard``) is installed
        as a ``PreToolUse`` hook.
        """
        kwargs: Dict[str, Any] = {
            "system_prompt": self.system_prompt,
            "model": self.model,
            "max_turns": self.max_turns,
            "session_id": self.session_id,
            "cwd": self.cwd,
            "skills": self.skills,
            "setting_sources": ["project"],
            "env": dict(self.extra_env),
            "permission_mode": self.permission_mode,
        }
        if self.mcp_server is not None:
            kwargs["mcp_servers"] = {self.mcp_server.name: self.mcp_server.sdk_server()}
            kwargs["allowed_tools"] = self.mcp_server.allowed_tools()
        if self.guard is not None:
            kwargs["hooks"] = self.guard.hooks()
        return ClaudeAgentOptions(**kwargs)

    @classmethod
    def for_demo(cls, **kwargs: Any) -> "RegulogAgentOptions":
        """Options for the regulatory adviser demo (``max_turns`` 20 unless given)."""
        kwargs.setdefault("max_turns", 20)
        return cls(**kwargs)
