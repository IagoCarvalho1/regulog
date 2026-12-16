"""
Two-Level Semantic Search

From paper Section 3.5:
Implements predicate-signature based semantic matching followed by
embedding-based fine-grained retrieval.

Two-level approach:
1. Coarse: Match concepts to predicate signatures (high precision, filters 1000s -> ~10)
2. Fine: Embedding retrieval within matched regulations (high recall, finds specific sections)

Example from paper:
Query: "Can I recommend crypto to 70-year-old client?"
Level 1: Matches COBS 9.2.1R, COBS 9.2.7R, MiFID Article 25 (contains relevant predicates)
Level 2: Finds specific sections within these regulations using embeddings
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

from regulog_search.signature_index import PredicateSignatureIndex
from regulog_search.concept_extractor import ConceptExtractor, ExtractedConcepts


@dataclass
class SearchResult:
    """Result from two-level search"""
    regulation_id: str
    document_id: str
    section_id: str
    page_number: int
    text_excerpt: str
    overall_score: float
    predicate_match_score: float  # Level 1 score
    embedding_score: float  # Level 2 score
    matched_predicates: List[str]
    provenance: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'regulation_id': self.regulation_id,
            'document_id': self.document_id,
            'section_id': self.section_id,
            'page_number': self.page_number,
            'text_excerpt': self.text_excerpt,
            'overall_score': self.overall_score,
            'predicate_match_score': self.predicate_match_score,
            'embedding_score': self.embedding_score,
            'matched_predicates': self.matched_predicates,
            'provenance': self.provenance
        }


class TwoLevelSemanticSearch:
    """
    Two-level semantic search combining predicate matching and embeddings.

    From paper:
    "This two-level approach combines coarse-grained predicate matching
    (high precision, identifies applicable regulatory domain) with
    fine-grained embedding retrieval (high recall, finds specific sections)."
    """

    def __init__(self,
                 signature_index: PredicateSignatureIndex,
                 concept_extractor: ConceptExtractor,
                 embedding_retriever: Optional[Any] = None):
        """
        Initialize two-level search.

        Args:
            signature_index: Predicate signature index
            concept_extractor: Concept extractor for queries
            embedding_retriever: Optional embedding-based retriever
        """
        self.signature_index = signature_index
        self.concept_extractor = concept_extractor
        self.embedding_retriever = embedding_retriever

        # Statistics
        self.search_stats = {
            'total_searches': 0,
            'avg_candidates_level1': 0.0,
            'avg_results_level2': 0.0,
            'avg_filtering_ratio': 0.0  # How much we filter down
        }

    async def search(self,
                    query: str,
                    top_k: int = 10,
                    level1_threshold: float = 0.3,
                    level2_enabled: bool = True) -> List[SearchResult]:
        """
        Perform two-level semantic search.

        Args:
            query: Natural language query
            top_k: Maximum results to return
            level1_threshold: Minimum predicate match score
            level2_enabled: Whether to perform level 2 (embedding) search

        Returns:
            List of SearchResult objects

        Example:
            Query: "Can I recommend crypto investment to my 70-year-old client?"

            Level 1 output:
            - COBS 9.2.1R (score: 0.85, predicates: client_knowledge, product_risk)
            - COBS 9.2.7R (score: 0.72, predicates: appropriateness_test)
            - MiFID Article 25 (score: 0.68, predicates: client_assessment)

            Level 2 output: Specific sections within these 3 regulations
        """
        self.search_stats['total_searches'] += 1

        # Level 1: Predicate signature matching
        level1_results = await self._level1_predicate_matching(
            query, threshold=level1_threshold
        )

        self.search_stats['avg_candidates_level1'] = (
            (self.search_stats['avg_candidates_level1'] * (self.search_stats['total_searches'] - 1) +
             len(level1_results)) / self.search_stats['total_searches']
        )

        if not level1_results:
            return []

        # Level 2: Embedding-based fine-grained retrieval
        if level2_enabled and self.embedding_retriever:
            final_results = await self._level2_embedding_retrieval(
                query, level1_results, top_k
            )
        else:
            # If level 2 disabled, convert level 1 results
            final_results = self._convert_level1_to_results(level1_results, top_k)

        self.search_stats['avg_results_level2'] = (
            (self.search_stats['avg_results_level2'] * (self.search_stats['total_searches'] - 1) +
             len(final_results)) / self.search_stats['total_searches']
        )

        # Calculate filtering ratio
        if self.signature_index.total_regulations > 0:
            filtering_ratio = len(level1_results) / self.signature_index.total_regulations
            self.search_stats['avg_filtering_ratio'] = (
                (self.search_stats['avg_filtering_ratio'] * (self.search_stats['total_searches'] - 1) +
                 filtering_ratio) / self.search_stats['total_searches']
            )

        return final_results

    async def _level1_predicate_matching(self,
                                        query: str,
                                        threshold: float) -> List[Tuple[str, float, List[str]]]:
        """
        Level 1: Coarse-grained predicate signature matching.

        Filters thousands of regulations to ~10 relevant ones.

        Returns:
            List of (regulation_id, score, matched_predicates)
        """
        # Extract concepts from query
        concepts: ExtractedConcepts = await self.concept_extractor.extract_concepts(query)

        # Query signature index with weighted concepts
        candidates = self.signature_index.query_by_concepts(
            concepts.weights,
            threshold=threshold,
            top_k=50  # Allow more candidates for level 2 filtering
        )

        # Enhance results with matched predicate information
        enhanced_results = []
        for reg_id, score in candidates:
            signature = self.signature_index.get_signature(reg_id)
            if signature:
                # Find which predicates matched
                matched_preds = []
                for pred_name, weight in concepts.weights.items():
                    if signature.get_predicate(pred_name):
                        matched_preds.append(pred_name)

                enhanced_results.append((reg_id, score, matched_preds))

        return enhanced_results

    async def _level2_embedding_retrieval(self,
                                         query: str,
                                         level1_candidates: List[Tuple[str, float, List[str]]],
                                         top_k: int) -> List[SearchResult]:
        """
        Level 2: Fine-grained embedding-based retrieval within matched regulations.

        Finds specific sections within the regulations identified in level 1.

        Args:
            query: Original query
            level1_candidates: Results from level 1 (reg_id, score, matched_predicates)
            top_k: Maximum results

        Returns:
            List of SearchResult with specific sections
        """
        if not self.embedding_retriever:
            return self._convert_level1_to_results(level1_candidates, top_k)

        # Extract regulation IDs for filtering
        candidate_reg_ids = [reg_id for reg_id, _, _ in level1_candidates]

        # Perform embedding search within these regulations
        # This is where we'd integrate with vector database
        embedding_results = await self.embedding_retriever.retrieve_within_regulations(
            query=query,
            regulation_ids=candidate_reg_ids,
            top_k=top_k
        )

        # Combine level 1 and level 2 scores
        combined_results = []
        level1_scores = {reg_id: score for reg_id, score, _ in level1_candidates}
        level1_predicates = {reg_id: preds for reg_id, _, preds in level1_candidates}

        for emb_result in embedding_results:
            reg_id = emb_result['regulation_id']
            level1_score = level1_scores.get(reg_id, 0.0)
            level2_score = emb_result['score']

            # Weighted combination (level 1 is 40%, level 2 is 60%)
            overall_score = 0.4 * level1_score + 0.6 * level2_score

            combined_results.append(SearchResult(
                regulation_id=reg_id,
                document_id=emb_result.get('document_id', reg_id),
                section_id=emb_result.get('section_id', ''),
                page_number=emb_result.get('page_number', 0),
                text_excerpt=emb_result.get('text', ''),
                overall_score=overall_score,
                predicate_match_score=level1_score,
                embedding_score=level2_score,
                matched_predicates=level1_predicates.get(reg_id, []),
                provenance={
                    'regulation_id': reg_id,
                    'section_id': emb_result.get('section_id', ''),
                    'page': emb_result.get('page_number', 0),
                    'matched_via': 'two_level_search'
                }
            ))

        # Sort by overall score
        combined_results.sort(key=lambda x: x.overall_score, reverse=True)
        return combined_results[:top_k]

    def _convert_level1_to_results(self,
                                   level1_results: List[Tuple[str, float, List[str]]],
                                   top_k: int) -> List[SearchResult]:
        """
        Convert level 1 results to SearchResult format when level 2 is disabled.
        """
        results = []
        for reg_id, score, matched_predicates in level1_results[:top_k]:
            signature = self.signature_index.get_signature(reg_id)

            results.append(SearchResult(
                regulation_id=reg_id,
                document_id=signature.document_source if signature else reg_id,
                section_id='',
                page_number=0,
                text_excerpt='',
                overall_score=score,
                predicate_match_score=score,
                embedding_score=0.0,
                matched_predicates=matched_predicates,
                provenance={
                    'regulation_id': reg_id,
                    'matched_via': 'predicate_signature_only'
                }
            ))

        return results

    def get_statistics(self) -> Dict[str, Any]:
        """Get search statistics"""
        return {
            **self.search_stats,
            'index_size': len(self.signature_index),
            'unique_predicates': len(self.signature_index.get_all_predicate_names())
        }

    def explain_search(self, query: str, result: SearchResult) -> str:
        """
        Generate human-readable explanation of why a result was returned.

        Useful for debugging and transparency.
        """
        explanation = [
            f"Query: {query}",
            f"Result: {result.regulation_id}",
            "",
            f"Level 1 (Predicate Matching): Score = {result.predicate_match_score:.2f}",
            f"  Matched predicates: {', '.join(result.matched_predicates)}",
            "",
            f"Level 2 (Embedding Similarity): Score = {result.embedding_score:.2f}",
            f"  Section: {result.section_id}",
            f"  Page: {result.page_number}",
            "",
            f"Overall Score: {result.overall_score:.2f}",
            "  (40% level 1 + 60% level 2)",
        ]
        return "\n".join(explanation)


# Mock embedding retriever for testing
class MockEmbeddingRetriever:
    """Mock retriever for testing when real embeddings aren't available"""

    async def retrieve_within_regulations(self,
                                         query: str,
                                         regulation_ids: List[str],
                                         top_k: int) -> List[Dict[str, Any]]:
        """Mock embedding retrieval"""
        results = []
        for i, reg_id in enumerate(regulation_ids[:top_k]):
            results.append({
                'regulation_id': reg_id,
                'document_id': f"doc_{reg_id}",
                'section_id': f"section_{i+1}",
                'page_number': i + 1,
                'text': f"Mock text for {reg_id}",
                'score': 0.9 - (i * 0.1)  # Decreasing scores
            })
        return results
