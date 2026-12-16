"""regulog-pipeline: Document → rules pipeline for regulog.

Multi-agent extraction, aggregation, conflict resolution, logic synthesis,
plus the queryable Squirrel verification objects flowing between stages.

Public surface::

    from regulog_pipeline import (
        # Agents
        BaseRegulogAgent, AgentResult,
        PDFProcessorAgent, RuleAggregatorAgent, ConflictResolverAgent,
        LogicSynthesizerAgent, QualityEvaluatorAgent,
        # Verification objects
        SquirrelVerificationObject, RuleExtractionObject,
        AggregatedRulesObject, ResolvedRulesObject, DatalogRulesObject,
        # Coordinator
        DocumentSetProcessor, SourceDocument, DocumentSetMetadata,
    )

The deterministic pipeline runs without an LLM provider; install ``regulog-llm``
to enable LLM-driven extraction / conflict rationalization. ``dspy-ai`` is
optional (extra ``[dspy]``) — without it the package falls back to a stub
ChainOfThought layer in :mod:`regulog_pipeline.agents._dspy_compat`.
"""

from __future__ import annotations

__version__ = "0.3.0"

# Agents
from regulog_pipeline.agents import (
    BaseRegulogAgent,
    AgentResult,
    AgentError,
    AgentValidationError,
    PDFProcessorAgent,
    PDFAnalysisAgent,
    RuleAggregatorAgent,
    ConflictResolverAgent,
    LogicSynthesizerAgent,
    QualityEvaluatorAgent,
)

# Squirrel verification objects
from regulog_pipeline.objects import (
    SquirrelVerificationObject,
    VerificationContext,
    RuleExtractionObject,
    ExtractedRule,
    AggregatedRulesObject,
    AggregatedRule,
    Conflict,
    RuleConflict,  # alias for Conflict
    ResolvedRulesObject,
    ResolvedRule,
    ConflictResolution,
    DatalogRulesObject,
    DatalogRule,
    PredicateSignature,
)

# Coordinator
from regulog_pipeline.coordinator import (
    DocumentSetProcessor,
    SourceDocument,
    DocumentSetMetadata,
    DocumentSetProcessingResult,
)

__all__ = [
    "__version__",
    # Agents
    "BaseRegulogAgent",
    "AgentResult",
    "AgentError",
    "AgentValidationError",
    "PDFProcessorAgent",
    "PDFAnalysisAgent",
    "RuleAggregatorAgent",
    "ConflictResolverAgent",
    "LogicSynthesizerAgent",
    "QualityEvaluatorAgent",
    # Verification objects
    "SquirrelVerificationObject",
    "VerificationContext",
    "RuleExtractionObject",
    "ExtractedRule",
    "AggregatedRulesObject",
    "AggregatedRule",
    "Conflict",
    "RuleConflict",
    "ResolvedRulesObject",
    "ResolvedRule",
    "ConflictResolution",
    "DatalogRulesObject",
    "DatalogRule",
    "PredicateSignature",
    # Coordinator
    "DocumentSetProcessor",
    "SourceDocument",
    "DocumentSetMetadata",
    "DocumentSetProcessingResult",
]
