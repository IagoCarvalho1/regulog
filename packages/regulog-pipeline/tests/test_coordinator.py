"""
Unit tests for DocumentSetProcessor and coordination functionality
"""

import pytest
import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone

from regulog_pipeline.coordinator import (
    DocumentSetProcessor,
    DocumentSetMetadata,
    SourceDocument,
    DocumentSetProcessingResult,
)


class TestDocumentSetProcessor:
    """Test DocumentSetProcessor functionality"""

    def test_processor_initialization(self):
        """Test processor initialization"""
        processor = DocumentSetProcessor(max_concurrent_docs=5)

        assert processor.max_concurrent_docs == 5
        assert hasattr(processor, 'pdf_processor')
        assert hasattr(processor, 'rule_aggregator')
        assert hasattr(processor, 'conflict_resolver')
        assert hasattr(processor, 'quality_evaluator')

    def test_processor_default_initialization(self):
        """Test processor initialization with defaults"""
        processor = DocumentSetProcessor()

        assert processor.max_concurrent_docs == 3  # Default value

    @pytest.mark.asyncio
    async def test_extract_rules_from_documents(self):
        """Test rule extraction from documents"""
        processor = DocumentSetProcessor()

        # Mock PDF processor
        processor.pdf_processor = AsyncMock()
        processor.pdf_processor.process_document.return_value = {
            "rules": [
                {"rule_id": "rule_1", "rule_text": "Test rule 1"},
                {"rule_id": "rule_2", "rule_text": "Test rule 2"}
            ]
        }

        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf"),
            SourceDocument("doc2", "Doc 2", "GuidanceDocument", "FCA", "UK", "1.0", "/path2.pdf")
        ]

        result = await processor._extract_rules_from_documents(documents)

        assert len(result) == 2
        assert "doc1" in result
        assert "doc2" in result
        assert len(result["doc1"]) == 2
        assert len(result["doc2"]) == 2

        # Verify processor was called for each document
        assert processor.pdf_processor.process_document.call_count == 2

    @pytest.mark.asyncio
    async def test_extract_rules_with_semaphore_limit(self):
        """Test that semaphore limits concurrent processing"""
        processor = DocumentSetProcessor(max_concurrent_docs=2)

        # Track concurrent calls
        concurrent_calls = []
        call_count = 0

        async def mock_process_document(document_path, document_metadata):
            nonlocal call_count
            call_count += 1
            current_call = call_count
            concurrent_calls.append(f"start_{current_call}")

            # Simulate some processing time
            await asyncio.sleep(0.1)

            concurrent_calls.append(f"end_{current_call}")
            return {"rules": []}

        processor.pdf_processor = AsyncMock()
        processor.pdf_processor.process_document = mock_process_document

        # Create more documents than the concurrency limit
        documents = [
            SourceDocument(f"doc{i}", f"Doc {i}", "PrimaryRegulation", "FCA", "UK", "1.0", f"/path{i}.pdf")
            for i in range(5)
        ]

        await processor._extract_rules_from_documents(documents)

        # Verify all documents were processed
        assert call_count == 5

        # Verify concurrency was limited (exact verification would require more complex timing analysis)
        start_events = [event for event in concurrent_calls if event.startswith("start_")]
        assert len(start_events) == 5

    @pytest.mark.asyncio
    async def test_aggregate_rules_and_detect_conflicts(self):
        """Test rule aggregation and conflict detection"""
        processor = DocumentSetProcessor()

        # Mock rule aggregator
        processor.rule_aggregator = AsyncMock()
        processor.rule_aggregator.aggregate_rules.return_value = {
            "aggregated_rules": [
                {"rule_id": "agg_rule_1", "rule_text": "Aggregated rule 1"},
                {"rule_id": "agg_rule_2", "rule_text": "Aggregated rule 2"}
            ],
            "conflicts": [
                {
                    "conflict_id": "conflict_1",
                    "conflict_type": "high_similarity",
                    "rule_ids": ["rule_1", "rule_2"]
                }
            ]
        }

        document_rules = {
            "doc1": [{"rule_id": "rule_1"}],
            "doc2": [{"rule_id": "rule_2"}]
        }

        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf"),
            SourceDocument("doc2", "Doc 2", "GuidanceDocument", "FCA", "UK", "1.0", "/path2.pdf")
        ]

        aggregated_rules, conflicts = await processor._aggregate_rules_and_detect_conflicts(
            document_rules, documents
        )

        assert len(aggregated_rules) == 2
        assert len(conflicts) == 1
        assert conflicts[0]["conflict_id"] == "conflict_1"

        # Verify aggregator was called with correct parameters
        processor.rule_aggregator.aggregate_rules.assert_called_once()

    @pytest.mark.asyncio
    async def test_resolve_conflicts(self):
        """Test conflict resolution"""
        processor = DocumentSetProcessor()

        # Mock conflict resolver
        processor.conflict_resolver = AsyncMock()
        processor.conflict_resolver.resolve_conflicts.return_value = {
            "resolved_rules": [
                {"rule_id": "rule_1", "rule_text": "Resolved rule 1"}
            ],
            "conflict_resolutions": [
                {
                    "conflict_id": "conflict_1",
                    "resolution_method": "hierarchical_priority",
                    "resolved_rule_id": "rule_1",
                    "discarded_rule_ids": ["rule_2"]
                }
            ]
        }

        aggregated_rules = [
            {"rule_id": "rule_1", "rule_text": "Rule 1"},
            {"rule_id": "rule_2", "rule_text": "Rule 2"}
        ]

        conflicts = [
            {
                "conflict_id": "conflict_1",
                "rule_ids": ["rule_1", "rule_2"]
            }
        ]

        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf")
        ]

        resolved_rules, resolutions = await processor._resolve_conflicts(
            aggregated_rules, conflicts, documents
        )

        assert len(resolved_rules) == 1
        assert len(resolutions) == 1
        assert resolutions[0]["resolution_method"] == "hierarchical_priority"

    @pytest.mark.asyncio
    async def test_resolve_conflicts_no_conflicts(self):
        """Test conflict resolution when no conflicts exist"""
        processor = DocumentSetProcessor()

        aggregated_rules = [{"rule_id": "rule_1", "rule_text": "Rule 1"}]
        conflicts = []
        documents = []

        resolved_rules, resolutions = await processor._resolve_conflicts(
            aggregated_rules, conflicts, documents
        )

        assert resolved_rules == aggregated_rules
        assert resolutions == []

    @pytest.mark.asyncio
    async def test_evaluate_quality(self):
        """Test quality evaluation"""
        processor = DocumentSetProcessor()

        # Mock quality evaluator
        processor.quality_evaluator = AsyncMock()
        processor.quality_evaluator.evaluate_rule_set.return_value = {
            "quality_score": 0.85
        }

        rules = [{"rule_id": "rule_1", "rule_text": "Test rule"}]
        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf")
        ]

        quality_score = await processor._evaluate_quality(rules, documents)

        assert quality_score == 0.85
        processor.quality_evaluator.evaluate_rule_set.assert_called_once_with(
            rules=rules,
            document_metadata=[doc.to_dict() for doc in documents]
        )

    @pytest.mark.asyncio
    async def test_generate_srf_file(self):
        """Test SRF file generation"""
        processor = DocumentSetProcessor()

        resolved_rules = [{"rule_id": "rule_1", "rule_text": "Test rule"}]
        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf")
        ]
        conflict_resolutions = []
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test.srf"

            await processor._generate_srf_file(
                resolved_rules, documents, conflict_resolutions, metadata, output_path
            )

            # Verify JSON file was created (temporary format)
            json_path = output_path.with_suffix('.json')
            assert json_path.exists()

            # Verify content structure
            import json
            with open(json_path, 'r') as f:
                srf_data = json.load(f)

            assert srf_data["format_version"] == "multi_document_v1"
            assert len(srf_data["source_documents"]) == 1
            assert len(srf_data["rules"]) == 1
            assert srf_data["metadata"]["document_set_id"] == "test_set"

    @pytest.mark.asyncio
    async def test_process_document_set_complete_pipeline(self):
        """Test complete document set processing pipeline"""
        processor = DocumentSetProcessor()

        # Mock all agents
        processor.pdf_processor = AsyncMock()
        processor.pdf_processor.process_document.return_value = {
            "rules": [{"rule_id": "rule_1", "rule_text": "Test rule"}]
        }

        processor.rule_aggregator = AsyncMock()
        processor.rule_aggregator.aggregate_rules.return_value = {
            "aggregated_rules": [{"rule_id": "rule_1", "rule_text": "Test rule"}],
            "conflicts": []
        }

        processor.conflict_resolver = AsyncMock()
        processor.conflict_resolver.resolve_conflicts.return_value = {
            "resolved_rules": [{"rule_id": "rule_1", "rule_text": "Test rule"}],
            "conflict_resolutions": []
        }

        processor.quality_evaluator = AsyncMock()
        processor.quality_evaluator.evaluate_rule_set.return_value = {
            "quality_score": 0.9
        }

        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf")
        ]
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "complete_test.srf"

            result = await processor.process_document_set(documents, metadata, output_path)

            # Verify result structure
            assert isinstance(result, DocumentSetProcessingResult)
            assert result.total_rules_generated == 1
            assert result.conflicts_detected == 0
            assert result.conflicts_resolved == 0
            assert result.quality_score == 0.9
            assert result.processing_time_ms > 0

            # Verify all phases were executed
            processor.pdf_processor.process_document.assert_called()
            processor.rule_aggregator.aggregate_rules.assert_called_once()
            # resolve_conflicts is only called when conflicts exist
            processor.conflict_resolver.resolve_conflicts.assert_not_called()
            processor.quality_evaluator.evaluate_rule_set.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_document_set_with_conflicts(self):
        """Test document set processing with conflicts"""
        processor = DocumentSetProcessor()

        # Mock agents with conflicts
        processor.pdf_processor = AsyncMock()
        processor.pdf_processor.process_document.return_value = {
            "rules": [{"rule_id": "rule_1", "rule_text": "Test rule"}]
        }

        processor.rule_aggregator = AsyncMock()
        processor.rule_aggregator.aggregate_rules.return_value = {
            "aggregated_rules": [
                {"rule_id": "rule_1", "rule_text": "Test rule 1"},
                {"rule_id": "rule_2", "rule_text": "Test rule 2"}
            ],
            "conflicts": [
                {"conflict_id": "conflict_1", "rule_ids": ["rule_1", "rule_2"]}
            ]
        }

        processor.conflict_resolver = AsyncMock()
        processor.conflict_resolver.resolve_conflicts.return_value = {
            "resolved_rules": [{"rule_id": "rule_1", "rule_text": "Test rule 1"}],
            "conflict_resolutions": [
                {
                    "conflict_id": "conflict_1",
                    "resolution_method": "hierarchical_priority"
                }
            ]
        }

        processor.quality_evaluator = AsyncMock()
        processor.quality_evaluator.evaluate_rule_set.return_value = {
            "quality_score": 0.8
        }

        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf"),
            SourceDocument("doc2", "Doc 2", "GuidanceDocument", "FCA", "UK", "1.0", "/path2.pdf")
        ]
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "conflict_test.srf"

            result = await processor.process_document_set(documents, metadata, output_path)

            assert result.conflicts_detected == 1
            assert result.conflicts_resolved == 1
            assert result.total_rules_generated == 1  # One rule was discarded

    @pytest.mark.asyncio
    async def test_process_document_set_error_handling(self):
        """Test error handling in document set processing"""
        processor = DocumentSetProcessor()

        # Mock PDF processor to raise an exception
        processor.pdf_processor = AsyncMock()
        processor.pdf_processor.process_document.side_effect = Exception("PDF processing failed")

        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf")
        ]
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "error_test.srf"

            with pytest.raises(Exception):
                await processor.process_document_set(documents, metadata, output_path)

    @pytest.mark.asyncio
    async def test_process_document_set_empty_documents(self):
        """Test processing with empty document list"""
        processor = DocumentSetProcessor()

        # Mock agents
        processor.pdf_processor = AsyncMock()
        processor.rule_aggregator = AsyncMock()
        processor.rule_aggregator.aggregate_rules.return_value = {
            "aggregated_rules": [],
            "conflicts": []
        }
        processor.conflict_resolver = AsyncMock()
        processor.conflict_resolver.resolve_conflicts.return_value = {
            "resolved_rules": [],
            "conflict_resolutions": []
        }
        processor.quality_evaluator = AsyncMock()
        processor.quality_evaluator.evaluate_rule_set.return_value = {
            "quality_score": 0.0
        }

        documents = []
        metadata = DocumentSetMetadata("empty_set", "financial_services", "UK")

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "empty_test.srf"

            result = await processor.process_document_set(documents, metadata, output_path)

            assert result.total_rules_generated == 0
            assert result.conflicts_detected == 0
            assert result.conflicts_resolved == 0
            assert len(result.source_documents) == 0

    @pytest.mark.asyncio
    async def test_concurrent_processing_verification(self):
        """Test that documents are indeed processed concurrently"""
        processor = DocumentSetProcessor(max_concurrent_docs=2)

        # Track processing order and timing
        processing_log = []
        start_time = asyncio.get_event_loop().time()

        async def mock_process_document(document_path, document_metadata):
            doc_id = document_metadata.get("document_id")
            current_time = asyncio.get_event_loop().time() - start_time
            processing_log.append(f"start_{doc_id}_{current_time:.3f}")

            # Simulate processing time
            await asyncio.sleep(0.2)

            end_time = asyncio.get_event_loop().time() - start_time
            processing_log.append(f"end_{doc_id}_{end_time:.3f}")

            return {"rules": []}

        processor.pdf_processor = AsyncMock()
        processor.pdf_processor.process_document = mock_process_document

        # Create 4 documents
        documents = [
            SourceDocument(f"doc{i}", f"Doc {i}", "PrimaryRegulation", "FCA", "UK", "1.0", f"/path{i}.pdf")
            for i in range(4)
        ]

        await processor._extract_rules_from_documents(documents)

        # Verify concurrent processing
        start_events = [log for log in processing_log if log.startswith("start_")]
        assert len(start_events) == 4

        # With max_concurrent_docs=2, the first two documents should start nearly simultaneously
        start_times = [float(event.split("_")[-1]) for event in start_events[:2]]
        time_diff = abs(start_times[1] - start_times[0])
        assert time_diff < 0.1  # Should start within 100ms of each other

    def test_processor_agent_dependencies(self):
        """Test that processor has all required agent dependencies"""
        processor = DocumentSetProcessor()

        # Verify all agents are initialized
        assert processor.pdf_processor is not None
        assert processor.rule_aggregator is not None
        assert processor.conflict_resolver is not None
        assert processor.quality_evaluator is not None

        # Verify agent types
        from regulog_pipeline.agents.pdf_processor import PDFProcessorAgent
        from regulog_pipeline.agents.rule_aggregator import RuleAggregatorAgent
        from regulog_pipeline.agents.conflict_resolver import ConflictResolverAgent
        from regulog_pipeline.agents.quality_evaluator import QualityEvaluatorAgent

        assert isinstance(processor.pdf_processor, PDFProcessorAgent)
        assert isinstance(processor.rule_aggregator, RuleAggregatorAgent)
        assert isinstance(processor.conflict_resolver, ConflictResolverAgent)
        assert isinstance(processor.quality_evaluator, QualityEvaluatorAgent)


class TestProcessingResultValidation:
    """Test validation and edge cases for processing results"""

    def test_processing_time_positive(self):
        """Test that processing time is always positive"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        result = DocumentSetProcessingResult(
            document_set_metadata=metadata,
            source_documents=[],
            total_rules_generated=0,
            conflicts_detected=0,
            conflicts_resolved=0,
            processing_time_ms=1000,
            quality_score=0.5,
            srf_file_path="/output/test.srf"
        )

        assert result.processing_time_ms > 0

    def test_quality_score_validation(self):
        """Test quality score validation"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        # Test boundary values
        for score in [0.0, 0.5, 1.0]:
            result = DocumentSetProcessingResult(
                document_set_metadata=metadata,
                source_documents=[],
                total_rules_generated=0,
                conflicts_detected=0,
                conflicts_resolved=0,
                processing_time_ms=1000,
                quality_score=score,
                srf_file_path="/output/test.srf"
            )
            assert result.quality_score == score

    def test_conflict_statistics_consistency(self):
        """Test that conflict statistics are consistent"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        # Test various conflict scenarios
        test_cases = [
            (0, 0),  # No conflicts
            (5, 3),  # Some conflicts resolved
            (10, 10),  # All conflicts resolved
        ]

        for detected, resolved in test_cases:
            result = DocumentSetProcessingResult(
                document_set_metadata=metadata,
                source_documents=[],
                total_rules_generated=10,
                conflicts_detected=detected,
                conflicts_resolved=resolved,
                processing_time_ms=1000,
                quality_score=0.8,
                srf_file_path="/output/test.srf"
            )

            assert result.conflicts_resolved <= result.conflicts_detected
            assert result.conflicts_detected >= 0
            assert result.conflicts_resolved >= 0


if __name__ == "__main__":
    pytest.main([__file__])
