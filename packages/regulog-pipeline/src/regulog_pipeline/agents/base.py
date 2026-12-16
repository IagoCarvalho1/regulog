"""
Base agent class for regulog agents with common functionality
"""

from abc import ABC, abstractmethod

try:
    import dspy
    DSPY_AVAILABLE = True
    # Define a custom metaclass that handles the conflict
    class AgentMeta(type(ABC), type(dspy.Module)):
        pass

    class BaseAgentClass(dspy.Module, ABC, metaclass=AgentMeta):
        pass
except ImportError:
    DSPY_AVAILABLE = False
    BaseAgentClass = ABC
from dataclasses import dataclass
from typing import Dict, Any, Optional
import time
import logging

try:
    import structlog
    logger = structlog.get_logger(__name__)
    STRUCTLOG_AVAILABLE = True
except ImportError:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    STRUCTLOG_AVAILABLE = False

@dataclass
class AgentResult:
    """Standard result format for all regulog agents"""
    agent_name: str
    result_data: Dict[str, Any]
    confidence_score: float
    processing_time_ms: int
    context_used: Dict[str, Any]
    metadata: Dict[str, Any]

class BaseRegulogAgent(BaseAgentClass):
    """Base class for all regulog agents with common functionality"""

    def __init__(self, agent_name: str, vertical: str = "financial_services"):
        if DSPY_AVAILABLE:
            super().__init__()
        self.agent_name = agent_name
        self.vertical = vertical
        self.context_retriever: Optional[Any] = None  # Will be set by coordinator
        if STRUCTLOG_AVAILABLE:
            self.logger = structlog.get_logger(f"regulog.agents.{agent_name}")
        else:
            self.logger = logging.getLogger(f"regulog.agents.{agent_name}")

    def set_context_retriever(self, context_retriever: Any) -> None:
        """Set the context retriever for embedding-based context injection"""
        self.context_retriever = context_retriever

    async def get_agent_context(self,
                              query: str,
                              max_tokens: int = 1200) -> Dict[str, Any]:
        """Retrieve relevant context for this agent using embeddings"""

        if not self.context_retriever:
            self.logger.warning("No context retriever available, using empty context")
            return {"patterns": [], "examples": [], "guidelines": []}

        try:
            context = await self.context_retriever.retrieve_context(
                query=query,
                agent_type=self.agent_name,
                vertical=self.vertical,
                max_tokens=max_tokens
            )

            self.logger.debug("Retrieved context",
                            patterns_count=len(context.get("patterns", [])),
                            examples_count=len(context.get("examples", [])))

            return context

        except Exception as e:
            self.logger.error("Failed to retrieve context", error=str(e))
            return {"patterns": [], "examples": [], "guidelines": []}

    def calculate_confidence(self, result: Any, context: Dict[str, Any]) -> float:
        """Calculate confidence score for the agent result"""

        # Base confidence calculation - can be overridden by specific agents
        base_confidence = 0.8

        # Adjust based on context quality
        context_quality = len(context.get("patterns", [])) / 10.0  # Normalize to 0-1
        context_adjustment = min(context_quality * 0.1, 0.1)

        # Adjust based on result completeness (to be implemented by subclasses)
        completeness_score = self.assess_result_completeness(result)

        final_confidence = min(base_confidence + context_adjustment + completeness_score, 1.0)

        return final_confidence

    def assess_result_completeness(self, result: Any) -> float:
        """Assess how complete the result is (to be overridden by subclasses)"""
        return 0.0

    def format_context_for_prompt(self, context: Dict[str, Any]) -> str:
        """Format retrieved context for inclusion in prompts"""

        formatted_parts = []

        if context.get("patterns"):
            patterns_text = "\n".join([f"- {pattern}" for pattern in context["patterns"][:5]])
            formatted_parts.append(f"Relevant Patterns:\n{patterns_text}")

        if context.get("examples"):
            examples_text = "\n".join([f"- {example}" for example in context["examples"][:3]])
            formatted_parts.append(f"Similar Examples:\n{examples_text}")

        if context.get("guidelines"):
            guidelines_text = "\n".join([f"- {guideline}" for guideline in context["guidelines"][:3]])
            formatted_parts.append(f"Guidelines:\n{guidelines_text}")

        return "\n\n".join(formatted_parts) if formatted_parts else "No specific context available."

    @abstractmethod
    async def process(self, input_data: Any, **kwargs) -> AgentResult:
        """Process input data and return structured result"""
        pass

    def create_result(self,
                     result_data: Dict[str, Any],
                     confidence_score: float,
                     processing_start_time: float,
                     context_used: Dict[str, Any],
                     **metadata) -> AgentResult:
        """Create standardized agent result"""

        processing_time_ms = int((time.time() - processing_start_time) * 1000)

        return AgentResult(
            agent_name=self.agent_name,
            result_data=result_data,
            confidence_score=confidence_score,
            processing_time_ms=processing_time_ms,
            context_used=context_used,
            metadata={
                "vertical": self.vertical,
                "timestamp": time.time(),
                **metadata
            }
        )

class AgentError(Exception):
    """Base exception for agent-related errors"""

    def __init__(self, agent_name: str, message: str, details: Optional[Dict[str, Any]] = None):
        self.agent_name = agent_name
        self.message = message
        self.details = details or {}
        super().__init__(f"Agent {agent_name}: {message}")

class AgentValidationError(AgentError):
    """Exception raised when agent validation fails"""
    pass

class AgentTimeoutError(AgentError):
    """Exception raised when agent processing times out"""
    pass

class AgentContextError(AgentError):
    """Exception raised when agent context retrieval fails"""
    pass
