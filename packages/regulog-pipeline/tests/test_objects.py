"""
Unit tests for Squirrel Verification Objects

Tests all verification objects:
- RuleExtractionObject
- AggregatedRulesObject
- ResolvedRulesObject
- DatalogRulesObject

Tests include:
- Validation logic (Ψ predicates)
- Queryable methods
- Compositional verification
- Provenance tracking
"""

import pytest
from regulog_pipeline.objects import (
    RuleExtractionObject,
    ExtractedRule,
    AggregatedRulesObject,
    AggregatedRule,
    RuleConflict,
    ResolvedRulesObject,
    ResolvedRule,
    ConflictResolution,
    DatalogRulesObject,
    DatalogRule,
    PredicateSignature as DatalogPredSig,
)


class TestRuleExtractionObject:
    """Tests for RuleExtractionObject"""

    def test_create_valid_object(self):
        """Test creating a valid RuleExtractionObject"""
        rule = ExtractedRule(
            rule_id="R001",
            rule_text="Firms must assess suitability",
            rule_type="mandatory",
            confidence=0.9,
            source_document="COBS.pdf",
            page_number=10,
            section_id="9.2.1R",
            modal_verb="must",
            entities=["firm", "client"],
            conditions=[]
        )

        obj = RuleExtractionObject(
            rules=[rule],
            metadata={"document_id": "COBS"},
            agent_name="PDFProcessor"
        )

        assert obj.validate()
        assert len(obj.rules) == 1
        assert obj.rules[0].rule_id == "R001"

    def test_validation_fails_without_source(self):
        """Test validation fails when rules lack source documents"""
        rule = ExtractedRule(
            rule_id="R001",
            rule_text="Test rule",
            rule_type="mandatory",
            confidence=0.9,
            source_document="",  # Missing source
            page_number=10,
            section_id="9.2.1R",
            modal_verb="must"
        )

        obj = RuleExtractionObject(
            rules=[rule],
            metadata={},
            agent_name="PDFProcessor"
        )

        assert not obj.validate()
        assert obj.verification_context is not None
        assert not obj.verification_context.is_valid

    def test_query_by_confidence(self):
        """Test querying rules by confidence threshold"""
        rules = [
            ExtractedRule("R001", "Rule 1", "mandatory", 0.9, "COBS.pdf", 1, "1.1", "must"),
            ExtractedRule("R002", "Rule 2", "mandatory", 0.7, "COBS.pdf", 2, "1.2", "must"),
            ExtractedRule("R003", "Rule 3", "mandatory", 0.5, "COBS.pdf", 3, "1.3", "should"),
        ]

        obj = RuleExtractionObject(rules, {}, "PDFProcessor")

        high_conf = obj.get_rules_by_confidence(0.8)
        assert len(high_conf) == 1
        assert high_conf[0].rule_id == "R001"

    def test_query_by_type(self):
        """Test querying rules by type"""
        rules = [
            ExtractedRule("R001", "Rule 1", "mandatory", 0.9, "COBS.pdf", 1, "1.1", "must"),
            ExtractedRule("R002", "Rule 2", "permissive", 0.9, "COBS.pdf", 2, "1.2", "may"),
            ExtractedRule("R003", "Rule 3", "mandatory", 0.9, "COBS.pdf", 3, "1.3", "shall"),
        ]

        obj = RuleExtractionObject(rules, {}, "PDFProcessor")

        mandatory = obj.get_rules_by_type("mandatory")
        assert len(mandatory) == 2
        assert all(r.rule_type == "mandatory" for r in mandatory)

    def test_query_with_lambda(self):
        """Test custom query with lambda function"""
        rules = [
            ExtractedRule("R001", "Must do X", "mandatory", 0.9, "COBS.pdf", 1, "1.1", "must"),
            ExtractedRule("R002", "Should do Y", "guidance", 0.7, "COBS.pdf", 2, "1.2", "should"),
            ExtractedRule("R003", "Must do Z", "mandatory", 0.8, "COBS.pdf", 3, "1.3", "must"),
        ]

        obj = RuleExtractionObject(rules, {}, "PDFProcessor")

        # Query for mandatory rules with high confidence
        result = obj.query(lambda r: r.rule_type == "mandatory" and r.confidence > 0.85)
        assert len(result) == 1
        assert result[0].rule_id == "R001"

    def test_get_provenance(self):
        """Test provenance tracking"""
        rule = ExtractedRule(
            "R001", "Test", "mandatory", 0.9, "COBS.pdf", 10, "9.2.1R", "must"
        )

        obj = RuleExtractionObject([rule], {"document_id": "COBS"}, "PDFProcessor")

        prov = obj.get_provenance("R001")
        assert prov is not None
        assert prov['source_document'] == "COBS.pdf"
        assert prov['page_number'] == 10
        assert prov['section_id'] == "9.2.1R"

    def test_get_verification_state(self):
        """Test verification state access"""
        rule = ExtractedRule(
            "R001", "Test", "mandatory", 0.9, "COBS.pdf", 10, "9.2.1R", "must"
        )

        obj = RuleExtractionObject([rule], {}, "PDFProcessor")

        state = obj.get_verification_state()
        assert 'verification_context' in state
        assert state['verification_context']['is_valid']
        assert 'validation_checks' in state['verification_context']


class TestAggregatedRulesObject:
    """Tests for AggregatedRulesObject"""

    def test_create_valid_object(self):
        """Test creating a valid AggregatedRulesObject"""
        agg_rule = AggregatedRule(
            aggregated_rule_id="agg_001",
            source_rule_ids=["R001", "R002"],
            rule_text="Combined rule",
            rule_type="mandatory",
            confidence=0.85,
            source_documents=["COBS.pdf", "MiFID.pdf"],
            is_merged=True,
            merge_strategy="consensus"
        )

        obj = AggregatedRulesObject(
            aggregated_rules=[agg_rule],
            conflicts=[],
            upstream_objects=[],
            metadata={},
            agent_name="RuleAggregator"
        )

        assert obj.validate()
        assert len(obj.aggregated_rules) == 1

    def test_validation_with_conflicts(self):
        """Test validation passes with detected conflicts"""
        agg_rule = AggregatedRule(
            "agg_001", ["R001"], "Test", "mandatory", 0.9, ["COBS.pdf"], False, None
        )

        conflict = RuleConflict(
            conflict_id="conflict_001",
            conflicting_rule_ids=["agg_001", "agg_002"],
            conflict_type="overlap",
            severity="medium",
            description="Test conflict",
            requires_manual_review=False
        )

        obj = AggregatedRulesObject(
            aggregated_rules=[agg_rule],
            conflicts=[conflict],
            upstream_objects=[],
            metadata={},
            agent_name="RuleAggregator"
        )

        # Should validate because conflicts were detected
        assert obj.validate()

    def test_get_conflicts_by_severity(self):
        """Test filtering conflicts by severity"""
        conflicts = [
            RuleConflict("C001", ["R1", "R2"], "duplicate", "high", "High severity", True),
            RuleConflict("C002", ["R3", "R4"], "overlap", "medium", "Medium severity", False),
            RuleConflict("C003", ["R5", "R6"], "overlap", "low", "Low severity", False),
        ]

        obj = AggregatedRulesObject(
            aggregated_rules=[],
            conflicts=conflicts,
            upstream_objects=[],
            metadata={},
            agent_name="RuleAggregator"
        )

        high = obj.get_conflicts_by_severity("high")
        assert len(high) == 1
        assert high[0].conflict_id == "C001"

        medium = obj.get_conflicts_by_severity("medium")
        assert len(medium) == 1

    def test_compositional_query_upstream(self):
        """Test querying upstream RuleExtractionObjects"""
        # Create upstream extraction objects
        extraction_rule = ExtractedRule(
            "R001", "Test", "mandatory", 0.9, "COBS.pdf", 10, "9.2.1R", "must"
        )
        extraction_obj = RuleExtractionObject(
            [extraction_rule],
            {"document_id": "COBS"},
            "PDFProcessor"
        )

        # Create aggregated object with upstream reference
        agg_rule = AggregatedRule(
            "agg_001", ["R001"], "Test", "mandatory", 0.9, ["COBS.pdf"], False, None
        )

        agg_obj = AggregatedRulesObject(
            aggregated_rules=[agg_rule],
            conflicts=[],
            upstream_objects=[extraction_obj],  # Store upstream
            metadata={},
            agent_name="RuleAggregator"
        )

        # Query upstream provenance
        prov = agg_obj.get_upstream_provenance("R001")
        assert len(prov) == 1
        assert prov[0]['source_document'] == "COBS.pdf"


class TestResolvedRulesObject:
    """Tests for ResolvedRulesObject"""

    def test_create_valid_object(self):
        """Test creating a valid ResolvedRulesObject"""
        resolved_rule = ResolvedRule(
            resolved_rule_id="resolved_001",
            source_aggregated_id="agg_001",
            rule_text="Resolved rule",
            rule_type="mandatory",
            confidence=0.9,
            resolution_applied=True,
            resolution_strategy="hierarchical_priority",
            resolution_rationale="Selected from primary regulation"
        )

        resolution = ConflictResolution(
            conflict_id="conflict_001",
            chosen_rule_id="agg_001",
            discarded_rule_ids=["agg_002"],
            resolution_strategy="hierarchical_priority",
            resolution_rationale="Primary regulation takes precedence",
            confidence_score=0.9,
            requires_manual_review=False
        )

        obj = ResolvedRulesObject(
            resolved_rules=[resolved_rule],
            conflict_resolutions=[resolution],
            upstream_object=None,
            metadata={},
            agent_name="ConflictResolver"
        )

        assert obj.validate()

    def test_validation_predicate_all_conflicts_resolved(self):
        """Test Ψ: ∀c ∈ Conflicts: resolved(c) ∨ escalated(c)"""
        # Create aggregated object with conflicts
        conflict1 = RuleConflict("C001", ["R1", "R2"], "overlap", "high", "Test", True)
        conflict2 = RuleConflict("C002", ["R3", "R4"], "duplicate", "medium", "Test", False)

        agg_obj = AggregatedRulesObject(
            aggregated_rules=[],
            conflicts=[conflict1, conflict2],
            upstream_objects=[],
            metadata={},
            agent_name="RuleAggregator"
        )

        # Create resolved object with only one resolution
        resolution1 = ConflictResolution(
            "C001", "R1", ["R2"], "hierarchical", "Test", 0.9, False
        )

        resolved_obj = ResolvedRulesObject(
            resolved_rules=[],
            conflict_resolutions=[resolution1],  # Only resolved C001, not C002!
            upstream_object=agg_obj,
            metadata={},
            agent_name="ConflictResolver"
        )

        # Should fail validation because C002 is unresolved
        assert not resolved_obj.validate()

    def test_get_rules_needing_review(self):
        """Test filtering rules that need manual review"""
        rules = [
            ResolvedRule("R1", "agg_1", "Test 1", "mandatory", 0.9, True, "hierarchical", "Auto"),
            ResolvedRule("R2", "agg_2", "Test 2", "mandatory", 0.5, False, None, None),
        ]

        resolutions = [
            ConflictResolution("C1", "agg_1", [], "hierarchical", "Auto", 0.9, False),
            ConflictResolution("C2", "agg_2", [], "manual_review", "Complex", 0.3, True),
        ]

        obj = ResolvedRulesObject(rules, resolutions, None, {}, "ConflictResolver")

        review_needed = obj.get_rules_needing_review()
        assert len(review_needed) == 1
        assert review_needed[0].confidence < 0.7


class TestDatalogRulesObject:
    """Tests for DatalogRulesObject"""

    def test_create_valid_object(self):
        """Test creating a valid DatalogRulesObject"""
        datalog_rule = DatalogRule(
            rule_id="dl_001",
            datalog_text="suitable(Client, Product) :- client_knowledge(Client, high).",
            rule_type="rule",
            predicates_used=["suitable", "client_knowledge"],
            source_resolved_id="resolved_001",
            confidence=0.9
        )

        pred_sig = DatalogPredSig(
            predicate_name="suitable",
            arity=2,
            type_signature=["Client", "Product"],
            source_regulation_id="COBS_9.2.1R",
            confidence=0.9,
            example_usage="suitable(client1, product1)"
        )

        obj = DatalogRulesObject(
            datalog_rules=[datalog_rule],
            predicate_signatures=[pred_sig],
            regulation_id="COBS_9.2.1R",
            upstream_object=None,
            metadata={},
            agent_name="LogicSynthesizer"
        )

        assert obj.validate()

    def test_validation_requires_rules_and_signatures(self):
        """Test validation requires both rules and signatures"""
        # Object with rules but no signatures should fail
        datalog_rule = DatalogRule(
            "dl_001", "test :- fact.", "rule", ["test", "fact"], "R001", 0.9
        )

        obj = DatalogRulesObject(
            datalog_rules=[datalog_rule],
            predicate_signatures=[],  # No signatures!
            regulation_id="TEST",
            upstream_object=None,
            metadata={},
            agent_name="LogicSynthesizer"
        )

        assert not obj.validate()

    def test_get_rules_by_predicate(self):
        """Test filtering rules by predicate usage"""
        rules = [
            DatalogRule("dl_001", "suitable(X,Y) :- test.", "rule", ["suitable", "test"], "R001", 0.9),
            DatalogRule("dl_002", "compliant(X) :- test.", "rule", ["compliant", "test"], "R002", 0.9),
            DatalogRule("dl_003", "suitable(X,Y) :- check.", "rule", ["suitable", "check"], "R003", 0.9),
        ]

        obj = DatalogRulesObject(
            datalog_rules=rules,
            predicate_signatures=[],
            regulation_id="TEST",
            upstream_object=None,
            metadata={},
            agent_name="LogicSynthesizer"
        )

        suitable_rules = obj.get_rules_by_predicate("suitable")
        assert len(suitable_rules) == 2
        assert all("suitable" in r.predicates_used for r in suitable_rules)

    def test_match_query_concepts(self):
        """Test matching query concepts to predicate signatures"""
        pred_sigs = [
            DatalogPredSig("client_knowledge", 3, ["Client", "Asset", "Level"], "COBS", 0.9, ""),
            DatalogPredSig("product_risk", 2, ["Product", "Risk"], "COBS", 0.9, ""),
            DatalogPredSig("suitable", 2, ["Client", "Product"], "COBS", 0.9, ""),
        ]

        obj = DatalogRulesObject(
            datalog_rules=[],
            predicate_signatures=pred_sigs,
            regulation_id="COBS_9.2.1R",
            upstream_object=None,
            metadata={},
            agent_name="LogicSynthesizer"
        )

        # Match concepts
        matches = obj.match_query_concepts(["client", "knowledge", "suitable"])
        assert len(matches) > 0
        assert any(sig.predicate_name == "client_knowledge" for sig in matches)

    def test_to_datalog_program(self):
        """Test generating executable Datalog program"""
        rules = [
            DatalogRule("dl_001", "suitable(X,Y) :- client(X), product(Y).", "rule", ["suitable"], "R001", 0.9),
            DatalogRule("dl_002", "client(alice).", "fact", ["client"], "R001", 0.9),
        ]

        obj = DatalogRulesObject(
            datalog_rules=rules,
            predicate_signatures=[],
            regulation_id="TEST",
            upstream_object=None,
            metadata={},
            agent_name="LogicSynthesizer"
        )

        program = obj.to_datalog_program()
        assert "suitable(X,Y) :- client(X), product(Y)." in program
        assert "client(alice)." in program


class TestSquirrelCodeGeneration:
    """Test Squirrel code generation for audit trails"""

    def test_rule_extraction_object_to_squirrel(self):
        """Test generating Squirrel code from RuleExtractionObject"""
        rule = ExtractedRule(
            "R001", "Test", "mandatory", 0.9, "COBS.pdf", 10, "9.2.1R", "must"
        )
        obj = RuleExtractionObject([rule], {}, "PDFProcessor")

        squirrel_code = obj.to_squirrel_code()
        assert "class RuleExtractionResult" in squirrel_code
        assert "function get_provenance" in squirrel_code
        assert "function validate" in squirrel_code

    def test_aggregated_rules_object_to_squirrel(self):
        """Test generating Squirrel code from AggregatedRulesObject"""
        agg_rule = AggregatedRule(
            "agg_001", ["R001"], "Test", "mandatory", 0.9, ["COBS.pdf"], False, None
        )
        obj = AggregatedRulesObject([agg_rule], [], [], {}, "RuleAggregator")

        squirrel_code = obj.to_squirrel_code()
        assert "class AggregatedRulesResult" in squirrel_code
        assert "function get_conflicts_by_severity" in squirrel_code


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
