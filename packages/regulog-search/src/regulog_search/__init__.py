"""regulog-search: Two-level semantic search over regulatory rule packs.

Combines predicate-signature matching (high precision) with embedding-based
fine-grained retrieval (high recall) to answer natural-language regulatory
queries against zvec-indexed corpora.
"""

from regulog_search.tool import ZVectorSearchTool, RegulationResult
from regulog_search.predicate_signature import (
    PredicateSignature,
    RegulationSignature,
    extract_predicate_signature_from_datalog,
)
from regulog_search.two_level import TwoLevelSemanticSearch, SearchResult
from regulog_search.concept_extractor import ConceptExtractor, ExtractedConcepts
from regulog_search.signature_index import PredicateSignatureIndex
from regulog_search.zvector_engine import ZVectorRuleIndex

__version__ = "0.3.0"

__all__ = [
    "ZVectorSearchTool",
    "RegulationResult",
    "PredicateSignature",
    "RegulationSignature",
    "extract_predicate_signature_from_datalog",
    "TwoLevelSemanticSearch",
    "SearchResult",
    "ConceptExtractor",
    "ExtractedConcepts",
    "PredicateSignatureIndex",
    "ZVectorRuleIndex",
    "__version__",
]
