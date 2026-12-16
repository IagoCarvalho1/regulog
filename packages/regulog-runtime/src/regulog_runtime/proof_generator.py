"""LLM proof-generator interface for the runtime.

Defines the abstract :class:`LLMProofGenerator` contract and the
:class:`ProofGenerationContext` input shape. Concrete generators (OpenAI,
Anthropic, local models, etc.) ship in the ``regulog-llm`` distribution and
are imported lazily by callers — this module never imports them.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from regulog_runtime.generated_code import GeneratedComplianceProof


@dataclass
class ProofGenerationContext:
    """Input context for generating a compliance proof.

    Encapsulates the scenario, retrieved regulations, client profile, and
    any additional context an :class:`LLMProofGenerator` needs to produce
    Datalog + Squirrel code for a specific compliance question.
    """

    scenario: Dict[str, Any]
    regulations: List[Dict[str, Any]]
    client_profile: Dict[str, Any]
    additional_context: Optional[Dict[str, Any]] = None

    def get_regulation_texts(self) -> List[str]:
        """Extract regulation text fields for prompt building."""
        return [reg.get("text", "") for reg in self.regulations]

    def get_regulation_ids(self) -> List[str]:
        """Extract regulation IDs."""
        return [reg.get("id", "") for reg in self.regulations]

    def to_prompt_dict(self) -> Dict[str, Any]:
        """Return a dictionary suitable for prompt templating."""
        return {
            "scenario": self.scenario,
            "regulations": self.regulations,
            "client_profile": self.client_profile,
            "additional_context": self.additional_context or {},
        }


class LLMProofGenerator(ABC):
    """Abstract interface for LLM-based proof generation.

    Concrete implementations live in ``regulog-llm`` (e.g.
    ``regulog_llm.openai.OpenAIProofGenerator``,
    ``regulog_llm.anthropic.AnthropicProofGenerator``,
    ``regulog_llm.local.LocalLLMProofGenerator``). The runtime imports them
    lazily, so this module has no dependency on a concrete provider SDK.
    """

    @abstractmethod
    async def generate_proof(
        self,
        context: ProofGenerationContext,
    ) -> GeneratedComplianceProof:
        """Generate a Datalog + Squirrel proof from the given context."""

    @abstractmethod
    async def validate_generation(
        self,
        proof: GeneratedComplianceProof,
    ) -> bool:
        """Validate a generated proof beyond basic syntax (e.g. predicate shape)."""

    @abstractmethod
    def get_model_info(self) -> Dict[str, str]:
        """Return LLM model metadata for the audit trail."""

    @abstractmethod
    def get_token_usage(self) -> Optional[Dict[str, int]]:
        """Return token usage from the most recent generation, if available."""


__all__ = [
    "ProofGenerationContext",
    "LLMProofGenerator",
]
