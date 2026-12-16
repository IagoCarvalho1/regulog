"""Agent SDK Configuration for regulog.

Provides pre-configured ClaudeAgentOptions tailored for regulatory
compliance workflows, with Ollama Cloud as the LLM backend.
"""

import os
from typing import Dict, Any, Optional
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions


class RegulogAgentOptions:
    """Pre-configured agent options for regulog regulatory advisor.

    Usage:
        options = RegulogAgentOptions()
        async for message in query(prompt="...", options=options.to_sdk_options()):
            print(message)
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

    def __init__(
        self,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_turns: Optional[int] = None,
        session_id: Optional[str] = None,
        cwd: Optional[Path] = None,
        skills: Optional[list] = None,
        extra_env: Optional[Dict[str, str]] = None,
    ):
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.3:latest")
        self.max_turns = max_turns or 50
        self.session_id = session_id
        self.cwd = cwd or Path.cwd()
        self.skills = skills or ["regulation-retriever", "compliance-proof-generator", "proof-executor", "response-grounding"]
        self.extra_env = extra_env or {}

    def to_sdk_options(self) -> ClaudeAgentOptions:
        """Convert to ClaudeAgentOptions for use with Agent SDK."""
        env = {
            "OLLAMA_MODEL": self.model,
            **self.extra_env,
        }
        if os.getenv("OLLAMA_API_KEY"):
            env["OLLAMA_API_KEY"] = os.getenv("OLLAMA_API_KEY")

        return ClaudeAgentOptions(
            system_prompt=self.system_prompt,
            model=self.model,
            max_turns=self.max_turns,
            session_id=self.session_id,
            cwd=self.cwd,
            skills=self.skills,
            setting_sources=["project"],
            env=env,
            permission_mode="acceptEdits",
            continue_conversation=True,
        )

    @classmethod
    def for_demo(cls, **kwargs: Any) -> "RegulogAgentOptions":
        """Create options optimized for the regulatory advisor demo."""
        return cls(
            system_prompt=cls.DEFAULT_SYSTEM_PROMPT,
            max_turns=20,
            **kwargs,
        )
