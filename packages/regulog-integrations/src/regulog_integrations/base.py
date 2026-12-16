"""Shared base classes for regulog framework integrations."""

from abc import ABC, abstractmethod
from typing import Dict, Any
import asyncio


def result_payload(result: Any) -> Dict[str, Any]:
    """The dict every adapter returns for a ``ComplianceResult``.

    ``compliant`` is ``False`` for both ``blocked`` and ``escalated``
    verdicts: an agent must not act unless ``compliant`` is ``True``.
    """
    return {
        "compliant": result.compliant,
        "verdict": getattr(result, "verdict", ""),
        "violations": result.violations,
        "regulations_cited": result.regulations_cited,
        "regulations_considered": getattr(result, "regulations_considered", []),
        "regulations_retrieved": getattr(result, "regulations_retrieved", []),
        "escalation_required": getattr(result, "escalation_required", False),
        "escalation_reasons": getattr(result, "escalation_reasons", []),
        "engines_run": getattr(result, "engines_run", []),
        "engines_consistent": getattr(result, "engines_consistent", None),
        "proof_id": result.proof_id,
    }


class BaseRegulogTool(ABC):
    """Wraps any regulog component as a callable tool.

    Subclasses should override `invoke` or `_arun`.
    """

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    async def _arun(self, **kwargs: Any) -> Any:
        """Async execution."""
        ...

    def _run(self, **kwargs: Any) -> Any:
        """Sync execution — defaults to running async in event loop."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, self._arun(**kwargs))
                return future.result()
        else:
            return asyncio.run(self._arun(**kwargs))


class BaseRegulogAgent(ABC):
    """Wraps any regulog agent as an async callable."""

    def __init__(self, name: str, system_prompt: str = ""):
        self.name = name
        self.system_prompt = system_prompt

    @abstractmethod
    async def __call__(self, user_input: str, **kwargs: Any) -> Dict[str, Any]:
        """Process user input and return response dict."""
        ...


class FrameworkAdapter(ABC):
    """Abstract base for framework-specific adapters."""

    @abstractmethod
    def get_tools(self) -> list:
        """Return list of framework-native tool objects."""
        ...

    @abstractmethod
    def get_agent(self) -> Any:
        """Return framework-native agent object."""
        ...
