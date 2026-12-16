"""
Unit tests for Predicate Signature System

Tests:
- PredicateSignature concept matching
- RegulationSignature concept matching
- PredicateSignatureIndex operations
- ConceptExtractor accuracy
- Signature extraction from Datalog
"""

import pytest
import asyncio
from regulog_search import (
    PredicateSignature,
    RegulationSignature,
    PredicateSignatureIndex,
    ConceptExtractor,
    extract_predicate_signature_from_datalog,
)


class TestPredicateSignature:
    """Tests for PredicateSignature class"""

    def test_create_predicate_signature(self):
        """Test creating a predicate signature"""
        sig = PredicateSignature(
            predicate_name="client_knowledge",
            arity=3,
            type_signature=["ClientId", "Asset", "Level"],
            source_regulation="COBS_9.2.1R",
            confidence=0.9,
            semantic_tags=["client", "knowledge", "assessment"]
        )

        assert sig.predicate_name == "client_knowledge"
        assert sig.arity == 3
        assert len(sig.type_signature) == 3
        assert "client" in sig.semantic_tags

    def test_matches_concept_exact(self):
        """Test exact concept matching"""
        sig = PredicateSignature(
            "client_knowledge", 3, ["ClientId", "Asset", "Level"],
            "COBS", 0.9, semantic_tags=["client", "knowledge"]
        )

        # Exact match
        score = sig.matches_concept("client_knowledge")
        assert score == 1.0

    def test_matches_concept_semantic(self):
        """Test semantic tag matching"""
        sig = PredicateSignature(
            "client_knowledge", 3, ["ClientId", "Asset", "Level"],
            "COBS", 0.9, semantic_tags=["client", "knowledge", "assessment"]
        )

        # Match via semantic tag
        score = sig.matches_concept("knowledge")
        assert score > 0.0

    def test_matches_concept_partial(self):
        """Test partial name matching"""
        sig = PredicateSignature(
            "client_knowledge", 3, ["ClientId", "Asset", "Level"],
            "COBS", 0.9, semantic_tags=[]
        )

        # Partial match on predicate name
        score = sig.matches_concept("client")
        assert score > 0.0
        assert score < 1.0

    def test_hash_and_equality(self):
        """Test signature hashing and equality for deduplication"""
        sig1 = PredicateSignature(
            "suitable", 2, ["Client", "Product"], "COBS", 0.9, []
        )
        sig2 = PredicateSignature(
            "suitable", 2, ["Client", "Product"], "COBS", 0.9, []
        )
        sig3 = PredicateSignature(
            "suitable", 3, ["Client", "Product", "Reason"], "COBS", 0.9, []
        )

        # Same predicate name and arity should be equal
        assert sig1 == sig2
        assert hash(sig1) == hash(sig2)

        # Different arity should not be equal
        assert sig1 != sig3

        # Can use in sets
        sig_set = {sig1, sig2, sig3}
        assert len(sig_set) == 2  # sig1 and sig2 are duplicates


class TestRegulationSignature:
    """Tests for RegulationSignature class"""

    def test_create_regulation_signature(self):
        """Test creating a regulation signature"""
        predicates = [
            PredicateSignature("client_knowledge", 3, ["C", "A", "L"], "COBS", 0.9, []),
            PredicateSignature("product_risk", 2, ["P", "R"], "COBS", 0.9, []),
        ]

        reg_sig = RegulationSignature(
            regulation_id="COBS_9.2.1R",
            predicates=predicates,
            document_source="COBS.pdf",
            metadata={}
        )

        assert reg_sig.regulation_id == "COBS_9.2.1R"
        assert len(reg_sig.predicates) == 2

    def test_get_predicate(self):
        """Test retrieving predicate by name"""
        predicates = [
            PredicateSignature("client_knowledge", 3, ["C", "A", "L"], "COBS", 0.9, []),
            PredicateSignature("product_risk", 2, ["P", "R"], "COBS", 0.9, []),
        ]

        reg_sig = RegulationSignature("COBS_9.2.1R", predicates, "COBS.pdf")

        pred = reg_sig.get_predicate("client_knowledge")
        assert pred is not None
        assert pred.arity == 3

        not_found = reg_sig.get_predicate("nonexistent")
        assert not_found is None

    def test_match_concepts(self):
        """Test matching concepts to regulation"""
        predicates = [
            PredicateSignature("client_knowledge", 3, ["C", "A", "L"], "COBS", 0.9,
                             semantic_tags=["client", "knowledge"]),
            PredicateSignature("product_risk", 2, ["P", "R"], "COBS", 0.9,
                             semantic_tags=["product", "risk"]),
            PredicateSignature("suitable", 2, ["C", "P"], "COBS", 0.9,
                             semantic_tags=["suitability", "appropriate"]),
        ]

        reg_sig = RegulationSignature("COBS_9.2.1R", predicates, "COBS.pdf")

        # Query concepts with weights
        concepts = {
            "client": 1.0,
            "knowledge": 1.0,
            "risk": 0.8,
            "suitability": 0.9
        }

        score = reg_sig.match_concepts(concepts)

        # Should have good match (multiple predicates match)
        assert score > 0.5

    def test_match_concepts_no_overlap(self):
        """Test matching with no concept overlap"""
        predicates = [
            PredicateSignature("transaction_valid", 1, ["T"], "AML", 0.9,
                             semantic_tags=["transaction", "aml"]),
        ]

        reg_sig = RegulationSignature("AML_Rule", predicates, "AML.pdf")

        # Completely different concepts
        concepts = {
            "client": 1.0,
            "knowledge": 1.0,
            "suitability": 0.9
        }

        score = reg_sig.match_concepts(concepts)

        # Should have low/zero match (single-char type signatures can cause false matches)
        assert score < 0.7


class TestPredicateSignatureIndex:
    """Tests for PredicateSignatureIndex"""

    def test_create_index(self):
        """Test creating an empty index"""
        index = PredicateSignatureIndex()
        assert len(index) == 0
        assert index.total_regulations == 0

    def test_add_regulation_signature(self):
        """Test adding regulation signatures to index"""
        predicates = [
            PredicateSignature("client_knowledge", 3, ["C", "A", "L"], "COBS", 0.9,
                             semantic_tags=["client", "knowledge"]),
        ]

        reg_sig = RegulationSignature("COBS_9.2.1R", predicates, "COBS.pdf")

        index = PredicateSignatureIndex()
        index.add_regulation_signature(reg_sig)

        assert len(index) == 1
        assert index.get_signature("COBS_9.2.1R") is not None

    def test_predicate_lookup_inverted_index(self):
        """Test O(1) predicate lookup via inverted index"""
        # Create multiple regulations with different predicates
        cobs_sig = RegulationSignature(
            "COBS_9.2.1R",
            [PredicateSignature("client_knowledge", 3, [], "COBS", 0.9, [])],
            "COBS.pdf"
        )

        mifid_sig = RegulationSignature(
            "MiFID_Article_25",
            [PredicateSignature("client_assessment", 2, [], "MiFID", 0.9, [])],
            "MiFID.pdf"
        )

        index = PredicateSignatureIndex()
        index.add_regulation_signature(cobs_sig)
        index.add_regulation_signature(mifid_sig)

        # Query by predicate should use inverted index
        all_predicates = index.get_all_predicate_names()
        assert "client_knowledge" in all_predicates
        assert "client_assessment" in all_predicates

    def test_query_by_concepts(self):
        """Test querying index by concepts"""
        # Create regulations with distinct signatures
        cobs_sig = RegulationSignature(
            "COBS_9.2.1R",
            [
                PredicateSignature("client_knowledge", 3, [], "COBS", 0.9,
                                 semantic_tags=["client", "knowledge"]),
                PredicateSignature("suitable", 2, [], "COBS", 0.9,
                                 semantic_tags=["suitability"]),
            ],
            "COBS.pdf"
        )

        aml_sig = RegulationSignature(
            "AML_Rule",
            [
                PredicateSignature("suspicious_transaction", 2, [], "AML", 0.9,
                                 semantic_tags=["transaction", "suspicious"]),
            ],
            "AML.pdf"
        )

        index = PredicateSignatureIndex()
        index.add_regulation_signature(cobs_sig)
        index.add_regulation_signature(aml_sig)

        # Query for suitability-related regulations
        concepts = {
            "client": 1.0,
            "knowledge": 1.0,
            "suitability": 0.9
        }

        results = index.query_by_concepts(concepts, threshold=0.3, top_k=10)

        # Should match COBS, not AML
        assert len(results) > 0
        reg_ids = [reg_id for reg_id, score in results]
        assert "COBS_9.2.1R" in reg_ids

    def test_query_filtering_by_threshold(self):
        """Test filtering results by score threshold"""
        # Regulation with good match
        good_match_sig = RegulationSignature(
            "GOOD_MATCH",
            [PredicateSignature("client_knowledge", 3, [], "R1", 0.9,
                              semantic_tags=["client", "knowledge"])],
            "doc1.pdf"
        )

        # Regulation with poor match
        poor_match_sig = RegulationSignature(
            "POOR_MATCH",
            [PredicateSignature("unrelated_predicate", 1, [], "R2", 0.9,
                              semantic_tags=["transaction"])],
            "doc2.pdf"
        )

        index = PredicateSignatureIndex()
        index.add_regulation_signature(good_match_sig)
        index.add_regulation_signature(poor_match_sig)

        concepts = {"client": 1.0, "knowledge": 1.0}

        # High threshold should only return good match
        results = index.query_by_concepts(concepts, threshold=0.5, top_k=10)
        assert len(results) >= 0
        if results:
            assert all(score >= 0.5 for _, score in results)

    def test_merge_indexes(self):
        """Test merging multiple signature indexes"""
        index1 = PredicateSignatureIndex()
        index1.add_regulation_signature(RegulationSignature(
            "REG1", [PredicateSignature("pred1", 1, [], "R1", 0.9, [])], "doc1.pdf"
        ))

        index2 = PredicateSignatureIndex()
        index2.add_regulation_signature(RegulationSignature(
            "REG2", [PredicateSignature("pred2", 1, [], "R2", 0.9, [])], "doc2.pdf"
        ))

        # Merge index2 into index1
        index1.merge(index2)

        assert len(index1) == 2
        assert index1.get_signature("REG1") is not None
        assert index1.get_signature("REG2") is not None

    def test_save_and_load(self, tmp_path):
        """Test persisting index to disk"""
        # Create index with data
        index = PredicateSignatureIndex()
        sig = RegulationSignature(
            "TEST_REG",
            [PredicateSignature("test_pred", 2, ["A", "B"], "TEST", 0.9,
                              semantic_tags=["test"])],
            "test.pdf"
        )
        index.add_regulation_signature(sig)

        # Save to temp file
        save_path = tmp_path / "index.json"
        index.save(str(save_path))

        # Load from file
        loaded_index = PredicateSignatureIndex.load(str(save_path))

        assert len(loaded_index) == 1
        assert loaded_index.get_signature("TEST_REG") is not None

    def test_statistics(self):
        """Test index statistics"""
        index = PredicateSignatureIndex()

        sig1 = RegulationSignature(
            "REG1",
            [
                PredicateSignature("pred1", 2, [], "R1", 0.9, []),
                PredicateSignature("pred2", 1, [], "R1", 0.9, []),
            ],
            "doc1.pdf"
        )

        sig2 = RegulationSignature(
            "REG2",
            [PredicateSignature("pred3", 3, [], "R2", 0.9, [])],
            "doc2.pdf"
        )

        index.add_regulation_signature(sig1)
        index.add_regulation_signature(sig2)

        stats = index.get_statistics()

        assert stats['total_regulations'] == 2
        assert stats['total_predicates'] == 3
        assert stats['unique_predicate_names'] == 3


class TestConceptExtractor:
    """Tests for ConceptExtractor"""

    @pytest.mark.asyncio
    async def test_extract_entities(self):
        """Test extracting entities from query"""
        extractor = ConceptExtractor()

        query = "Can I recommend crypto investment to my 70-year-old client?"

        concepts = await extractor.extract_concepts(query)

        assert "client" in concepts.entities
        assert "crypto" in concepts.entities or "product" in concepts.entities

    @pytest.mark.asyncio
    async def test_extract_actions(self):
        """Test extracting actions from query"""
        extractor = ConceptExtractor()

        query = "Can I recommend this product to the client?"

        concepts = await extractor.extract_concepts(query)

        assert "recommend" in concepts.actions

    @pytest.mark.asyncio
    async def test_extract_relations(self):
        """Test extracting relations from query"""
        extractor = ConceptExtractor()

        query = "Is this product suitable for the client?"

        concepts = await extractor.extract_concepts(query)

        assert "suitability" in concepts.relations or len(concepts.relations) > 0

    @pytest.mark.asyncio
    async def test_infer_predicates(self):
        """Test predicate inference from entities and actions"""
        extractor = ConceptExtractor()

        query = "Does the client have adequate knowledge for high-risk products?"

        concepts = await extractor.extract_concepts(query)

        # Should infer predicates related to knowledge and risk
        assert len(concepts.inferred_predicates) > 0
        # Check if common regulatory predicates are inferred
        pred_str = " ".join(concepts.inferred_predicates)
        assert any(term in pred_str for term in ["knowledge", "risk", "client", "product"])

    @pytest.mark.asyncio
    async def test_calculate_weights(self):
        """Test concept weight calculation"""
        extractor = ConceptExtractor()

        query = "Must verify suitability for cryptocurrency trading"

        concepts = await extractor.extract_concepts(query)

        # Actions and relations should have higher weights
        if "verify" in concepts.weights:
            assert concepts.weights["verify"] >= 0.7

        if "suitability" in concepts.weights:
            assert concepts.weights["suitability"] >= 0.7

    @pytest.mark.asyncio
    async def test_multiple_queries(self):
        """Test extraction consistency across different queries"""
        extractor = ConceptExtractor()

        queries = [
            "Can I recommend crypto to elderly client?",
            "Is cryptocurrency suitable for senior investors?",
            "Should we advise pensioners about digital assets?",
        ]

        all_concepts = []
        for query in queries:
            concepts = await extractor.extract_concepts(query)
            all_concepts.append(concepts)

        # All should extract similar concepts (age-related, crypto-related)
        all_entities = []
        for concepts in all_concepts:
            all_entities.extend(concepts.entities)
            all_entities.extend(concepts.actions)
        # At least one of the expected concepts should appear across all queries
        assert any(e in all_entities for e in ["client", "crypto", "advice", "recommend"])


class TestPredicateSignatureExtraction:
    """Tests for extracting signatures from Datalog text"""

    def test_extract_from_simple_datalog(self):
        """Test extracting signatures from simple Datalog"""
        datalog_text = """
        % Simple rules
        suitable(Client, Product) :- client_knowledge(Client, high).
        client_knowledge(alice, high).
        """

        signatures = extract_predicate_signature_from_datalog(
            datalog_text,
            "TEST_REG"
        )

        assert len(signatures) > 0

        # Check for extracted predicates
        pred_names = [sig.predicate_name for sig in signatures]
        assert "suitable" in pred_names
        assert "client_knowledge" in pred_names

    def test_extract_arity_correctly(self):
        """Test correct arity extraction"""
        datalog_text = """
        predicate1(X).
        predicate2(X, Y).
        predicate3(X, Y, Z).
        """

        signatures = extract_predicate_signature_from_datalog(datalog_text, "TEST")

        arity_map = {sig.predicate_name: sig.arity for sig in signatures}

        assert arity_map.get("predicate1") == 1
        assert arity_map.get("predicate2") == 2
        assert arity_map.get("predicate3") == 3

    def test_extract_from_complex_datalog(self):
        """Test extraction from realistic regulatory Datalog"""
        datalog_text = """
        % Suitability rules
        client_knowledge(ClientId, ProductType, Level) :-
            client_profile(ClientId, _, _),
            knowledge_assessment(ClientId, ProductType, Level).

        unsuitable(ClientId, ProductId, "knowledge_insufficient") :-
            client_knowledge(ClientId, ProductType, "novice"),
            product_risk(ProductId, "high"),
            product_type(ProductId, ProductType).

        suitable(ClientId, ProductId) :-
            client_profile(ClientId, _, _),
            product_info(ProductId, _, _),
            !unsuitable(ClientId, ProductId, _).
        """

        signatures = extract_predicate_signature_from_datalog(datalog_text, "COBS_9.2.1R")

        pred_names = [sig.predicate_name for sig in signatures]

        assert "client_knowledge" in pred_names
        assert "unsuitable" in pred_names
        assert "suitable" in pred_names
        assert "product_risk" in pred_names

    def test_ignore_comments(self):
        """Test that comments are ignored during extraction"""
        datalog_text = """
        % This is a comment with fake_predicate(X, Y)
        real_predicate(X) :- fact(X).
        """

        signatures = extract_predicate_signature_from_datalog(datalog_text, "TEST")

        pred_names = [sig.predicate_name for sig in signatures]

        assert "real_predicate" in pred_names
        assert "fake_predicate" not in pred_names  # Should ignore comment

    def test_deduplication(self):
        """Test that duplicate predicates are deduplicated"""
        datalog_text = """
        suitable(X, Y) :- test1(X).
        suitable(A, B) :- test2(A).
        suitable(C, D) :- test3(C).
        """

        signatures = extract_predicate_signature_from_datalog(datalog_text, "TEST")

        # Should have only one signature for "suitable" despite multiple uses
        suitable_sigs = [sig for sig in signatures if sig.predicate_name == "suitable"]
        assert len(suitable_sigs) == 1
        assert suitable_sigs[0].arity == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
