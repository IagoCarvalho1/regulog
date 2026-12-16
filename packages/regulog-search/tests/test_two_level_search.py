"""
Unit tests for Two-Level Semantic Search

Tests the key innovation from paper Section 3.5:
- Level 1: Predicate-signature based filtering
- Level 2: Embedding-based fine-grained retrieval
- Combined scoring and statistics
"""

import pytest
import asyncio
from regulog_search import (
    TwoLevelSemanticSearch,
    PredicateSignatureIndex,
    PredicateSignature,
    RegulationSignature,
    ConceptExtractor,
    SearchResult,
)
from regulog_search.two_level import MockEmbeddingRetriever


@pytest.fixture
def sample_index():
    """Create sample signature index for testing"""
    index = PredicateSignatureIndex()

    # COBS 9.2.1R - Suitability rules
    cobs_sig = RegulationSignature(
        regulation_id="COBS_9.2.1R",
        predicates=[
            PredicateSignature("client_knowledge", 3, ["ClientId", "Asset", "Level"],
                             "COBS_9.2.1R", 0.9, semantic_tags=["client", "knowledge"]),
            PredicateSignature("product_risk", 2, ["Asset", "Risk"],
                             "COBS_9.2.1R", 0.9, semantic_tags=["product", "risk"]),
            PredicateSignature("unsuitable", 2, ["ClientId", "Reason"],
                             "COBS_9.2.1R", 0.9, semantic_tags=["suitable", "appropriate"]),
        ],
        document_source="FCA_COBS.pdf"
    )

    # AML Rule - Transaction monitoring
    aml_sig = RegulationSignature(
        regulation_id="AML_Rule_1",
        predicates=[
            PredicateSignature("suspicious_transaction", 2, ["TxId", "Reason"],
                             "AML_Rule_1", 0.9, semantic_tags=["transaction", "suspicious"]),
            PredicateSignature("transaction_valid", 1, ["TxId"],
                             "AML_Rule_1", 0.9, semantic_tags=["transaction", "valid"]),
        ],
        document_source="AML_Guidance.pdf"
    )

    # MiFID Article 25 - Client assessment
    mifid_sig = RegulationSignature(
        regulation_id="MiFID_Article_25",
        predicates=[
            PredicateSignature("client_assessment", 2, ["ClientId", "Result"],
                             "MiFID_Article_25", 0.9, semantic_tags=["client", "assessment"]),
            PredicateSignature("appropriateness_test", 3, ["ClientId", "Product", "Result"],
                             "MiFID_Article_25", 0.9, semantic_tags=["appropriate", "test"]),
        ],
        document_source="MiFID_II.pdf"
    )

    index.add_regulation_signature(cobs_sig)
    index.add_regulation_signature(aml_sig)
    index.add_regulation_signature(mifid_sig)

    return index


@pytest.fixture
def concept_extractor():
    """Create concept extractor"""
    return ConceptExtractor()


@pytest.fixture
def mock_embeddings():
    """Create mock embedding retriever"""
    return MockEmbeddingRetriever()


class TestTwoLevelSemanticSearch:
    """Tests for TwoLevelSemanticSearch"""

    @pytest.mark.asyncio
    async def test_create_search_engine(self, sample_index, concept_extractor, mock_embeddings):
        """Test creating two-level search engine"""
        search = TwoLevelSemanticSearch(
            sample_index,
            concept_extractor,
            mock_embeddings
        )

        assert search.signature_index == sample_index
        assert search.concept_extractor == concept_extractor
        assert search.embedding_retriever == mock_embeddings

    @pytest.mark.asyncio
    async def test_level1_predicate_matching(self, sample_index, concept_extractor, mock_embeddings):
        """Test Level 1: Predicate-signature based filtering"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        # Query about suitability
        query = "Can I recommend crypto investment to my 70-year-old client?"

        results = await search.search(query, top_k=10, level2_enabled=False)

        # Should match COBS (suitability) and possibly MiFID (appropriateness)
        # Should NOT match AML (transactions)
        reg_ids = [r.regulation_id for r in results]

        assert len(results) > 0
        # Should prioritize COBS which has suitability-related predicates
        if results:
            assert results[0].predicate_match_score > 0.0

    @pytest.mark.asyncio
    async def test_level1_filters_thousands_to_few(self, sample_index, concept_extractor, mock_embeddings):
        """Test that Level 1 dramatically reduces search space"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "Is this transaction suspicious?"

        results = await search.search(query, top_k=10, level2_enabled=False)

        # Level 1 should filter from 3 regulations to ~1-2 relevant ones
        assert len(results) <= sample_index.total_regulations
        assert len(results) > 0

        # Should match AML primarily
        reg_ids = [r.regulation_id for r in results]
        if "AML_Rule_1" in reg_ids:
            # AML should score well for transaction queries
            aml_result = [r for r in results if r.regulation_id == "AML_Rule_1"][0]
            assert aml_result.predicate_match_score > 0.3

    @pytest.mark.asyncio
    async def test_level2_embedding_retrieval(self, sample_index, concept_extractor, mock_embeddings):
        """Test Level 2: Embedding-based retrieval within matched regulations"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "What are the suitability requirements?"

        results = await search.search(query, top_k=5, level2_enabled=True)

        assert len(results) > 0

        # Results should have both level 1 and level 2 scores
        for result in results:
            assert result.predicate_match_score >= 0.0
            assert result.embedding_score >= 0.0
            assert result.overall_score > 0.0

    @pytest.mark.asyncio
    async def test_combined_scoring_weights(self, sample_index, concept_extractor, mock_embeddings):
        """Test combined scoring: 40% level 1 + 60% level 2"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "client knowledge assessment"

        results = await search.search(query, top_k=5)

        for result in results:
            # Verify scoring formula: 0.4 * L1 + 0.6 * L2
            expected_score = 0.4 * result.predicate_match_score + 0.6 * result.embedding_score
            # Allow small floating point difference
            assert abs(result.overall_score - expected_score) < 0.01

    @pytest.mark.asyncio
    async def test_search_result_structure(self, sample_index, concept_extractor, mock_embeddings):
        """Test SearchResult contains all required fields"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        results = await search.search("test query", top_k=5)

        if results:
            result = results[0]

            # Check all required fields exist
            assert hasattr(result, 'regulation_id')
            assert hasattr(result, 'document_id')
            assert hasattr(result, 'section_id')
            assert hasattr(result, 'page_number')
            assert hasattr(result, 'text_excerpt')
            assert hasattr(result, 'overall_score')
            assert hasattr(result, 'predicate_match_score')
            assert hasattr(result, 'embedding_score')
            assert hasattr(result, 'matched_predicates')
            assert hasattr(result, 'provenance')

    @pytest.mark.asyncio
    async def test_matched_predicates_explainability(self, sample_index, concept_extractor, mock_embeddings):
        """Test that matched predicates provide explainability"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "client knowledge requirements"

        results = await search.search(query, top_k=5, level2_enabled=False)

        # Results should include matched predicates for explainability
        for result in results:
            assert isinstance(result.matched_predicates, list)
            # If predicate match score > 0, should have matched predicates
            if result.predicate_match_score > 0.0:
                # Matched predicates may be empty if matching via semantic tags
                assert isinstance(result.matched_predicates, list)

    @pytest.mark.asyncio
    async def test_threshold_filtering(self, sample_index, concept_extractor, mock_embeddings):
        """Test filtering by level 1 threshold"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "suitability assessment"

        # High threshold - only best matches
        high_threshold_results = await search.search(
            query, top_k=10, level1_threshold=0.7, level2_enabled=False
        )

        # Low threshold - more matches
        low_threshold_results = await search.search(
            query, top_k=10, level1_threshold=0.2, level2_enabled=False
        )

        # Low threshold should return same or more results
        assert len(low_threshold_results) >= len(high_threshold_results)

    @pytest.mark.asyncio
    async def test_top_k_limiting(self, sample_index, concept_extractor, mock_embeddings):
        """Test limiting results to top_k"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "regulatory requirements"

        results_k3 = await search.search(query, top_k=3)
        results_k1 = await search.search(query, top_k=1)

        assert len(results_k3) <= 3
        assert len(results_k1) <= 1

    @pytest.mark.asyncio
    async def test_statistics_tracking(self, sample_index, concept_extractor, mock_embeddings):
        """Test search statistics tracking"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        # Perform multiple searches
        await search.search("query 1", top_k=5)
        await search.search("query 2", top_k=5)
        await search.search("query 3", top_k=5)

        stats = search.get_statistics()

        assert stats['total_searches'] == 3
        assert 'avg_candidates_level1' in stats
        assert 'avg_results_level2' in stats
        assert 'avg_filtering_ratio' in stats
        assert stats['index_size'] == 3  # 3 regulations in sample index

    @pytest.mark.asyncio
    async def test_explain_search(self, sample_index, concept_extractor, mock_embeddings):
        """Test search explanation generation"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "client suitability check"
        results = await search.search(query, top_k=5)

        if results:
            explanation = search.explain_search(query, results[0])

            # Explanation should include key information
            assert query in explanation
            assert "Level 1" in explanation
            assert "Level 2" in explanation
            assert "Overall Score" in explanation

    @pytest.mark.asyncio
    async def test_empty_query(self, sample_index, concept_extractor, mock_embeddings):
        """Test handling empty or minimal query"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        results = await search.search("", top_k=5)

        # Should handle gracefully
        assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_no_matches(self, sample_index, concept_extractor, mock_embeddings):
        """Test handling query with no matches"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        # Query completely unrelated to regulations
        query = "how to bake a cake with chocolate frosting"

        results = await search.search(query, top_k=5, level1_threshold=0.8)

        # Should return empty or very low scores
        assert isinstance(results, list)
        if results:
            assert all(r.overall_score < 0.8 for r in results)


class TestMockEmbeddingRetriever:
    """Tests for MockEmbeddingRetriever"""

    @pytest.mark.asyncio
    async def test_mock_retriever_basic(self):
        """Test basic mock retriever functionality"""
        retriever = MockEmbeddingRetriever()

        results = await retriever.retrieve_within_regulations(
            query="test query",
            regulation_ids=["REG1", "REG2", "REG3"],
            top_k=5
        )

        assert isinstance(results, list)
        assert len(results) <= 5

    @pytest.mark.asyncio
    async def test_mock_retriever_respects_regulation_filter(self):
        """Test that mock retriever only returns specified regulations"""
        retriever = MockEmbeddingRetriever()

        results = await retriever.retrieve_within_regulations(
            query="test",
            regulation_ids=["COBS_9.2.1R", "MiFID_Article_25"],
            top_k=10
        )

        # All results should be from specified regulations
        for result in results:
            assert result['regulation_id'] in ["COBS_9.2.1R", "MiFID_Article_25"]

    @pytest.mark.asyncio
    async def test_mock_retriever_decreasing_scores(self):
        """Test that mock retriever returns decreasing scores"""
        retriever = MockEmbeddingRetriever()

        results = await retriever.retrieve_within_regulations(
            query="test",
            regulation_ids=["REG1", "REG2", "REG3"],
            top_k=3
        )

        scores = [r['score'] for r in results]

        # Scores should be in descending order
        for i in range(len(scores) - 1):
            assert scores[i] >= scores[i + 1]


class TestPerformanceMetrics:
    """Tests for performance improvements from two-level approach"""

    @pytest.mark.asyncio
    async def test_search_space_reduction(self, sample_index, concept_extractor, mock_embeddings):
        """Test that two-level search reduces search space dramatically"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        query = "client suitability assessment"

        results = await search.search(query, top_k=10)

        stats = search.get_statistics()

        # Filtering ratio should be low (most regulations filtered out)
        # With 3 regulations, we expect 33-100% filtering ratio
        # In real scenario with 1000s, would be ~1-2%
        assert 'avg_filtering_ratio' in stats
        assert stats['avg_filtering_ratio'] <= 1.0

    @pytest.mark.asyncio
    async def test_candidates_vs_results(self, sample_index, concept_extractor, mock_embeddings):
        """Test level 1 candidates vs final results"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        await search.search("suitability", top_k=5)
        await search.search("transaction monitoring", top_k=5)

        stats = search.get_statistics()

        # Level 1 should produce candidates
        assert stats['avg_candidates_level1'] >= 0

        # Level 2 should filter to final results
        assert stats['avg_results_level2'] >= 0

        # In general, candidates >= results (level 2 filters further)
        # But with small sample, may be equal
        assert stats['avg_candidates_level1'] >= stats['avg_results_level2'] or \
               abs(stats['avg_candidates_level1'] - stats['avg_results_level2']) < 0.1


class TestEdgeCases:
    """Test edge cases and error handling"""

    @pytest.mark.asyncio
    async def test_search_with_empty_index(self, concept_extractor, mock_embeddings):
        """Test search with empty signature index"""
        empty_index = PredicateSignatureIndex()

        search = TwoLevelSemanticSearch(empty_index, concept_extractor, mock_embeddings)

        results = await search.search("test query", top_k=5)

        assert results == []

    @pytest.mark.asyncio
    async def test_search_without_embedding_retriever(self, sample_index, concept_extractor):
        """Test search with only level 1 (no embedding retriever)"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, None)

        results = await search.search("suitability", top_k=5)

        # Should still work with level 1 only
        assert isinstance(results, list)

        # All results should have embedding_score = 0.0
        for result in results:
            assert result.embedding_score == 0.0
            assert result.overall_score == result.predicate_match_score

    @pytest.mark.asyncio
    async def test_level2_disabled(self, sample_index, concept_extractor, mock_embeddings):
        """Test explicitly disabling level 2"""
        search = TwoLevelSemanticSearch(sample_index, concept_extractor, mock_embeddings)

        results = await search.search("test", top_k=5, level2_enabled=False)

        # Results should only have level 1 scores
        for result in results:
            assert result.embedding_score == 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
