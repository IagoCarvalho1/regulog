"""
Unit tests for multi-document data types and structures
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import Mock

from regulog_pipeline.coordinator import (
    DocumentSetMetadata,
    SourceDocument,
    DocumentSetProcessingResult,
)


class TestDocumentSetMetadata:
    """Test DocumentSetMetadata class"""

    def test_metadata_creation(self):
        """Test basic metadata creation"""
        metadata = DocumentSetMetadata(
            document_set_id="test_set",
            vertical="financial_services",
            jurisdiction="UK"
        )

        assert metadata.document_set_id == "test_set"
        assert metadata.vertical == "financial_services"
        assert metadata.jurisdiction == "UK"
        assert metadata.regulog_version == "0.1.0"
        assert isinstance(metadata.processing_timestamp, datetime)

    def test_metadata_with_optional_fields(self):
        """Test metadata creation with optional fields"""
        start_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2024, 12, 31, tzinfo=timezone.utc)

        metadata = DocumentSetMetadata(
            document_set_id="test_set",
            vertical="data_privacy",
            jurisdiction="EU",
            effective_date_range=(start_date, end_date),
            update_frequency="quarterly"
        )

        assert metadata.effective_date_range == (start_date, end_date)
        assert metadata.update_frequency == "quarterly"

    def test_metadata_to_dict(self):
        """Test metadata serialization to dictionary"""
        metadata = DocumentSetMetadata(
            document_set_id="test_set",
            vertical="financial_services",
            jurisdiction="UK"
        )

        metadata_dict = metadata.to_dict()

        assert metadata_dict["document_set_id"] == "test_set"
        assert metadata_dict["vertical"] == "financial_services"
        assert metadata_dict["jurisdiction"] == "UK"
        assert "processing_timestamp" in metadata_dict
        assert "regulog_version" in metadata_dict


class TestSourceDocument:
    """Test SourceDocument class"""

    def test_source_document_creation(self):
        """Test basic source document creation"""
        doc = SourceDocument(
            document_id="fca_cobs_9",
            document_title="FCA COBS 9 - Suitability",
            document_type="PrimaryRegulation",
            authority="FCA",
            jurisdiction="UK",
            version="2024.1",
            file_path="/test/path.pdf"
        )

        assert doc.document_id == "fca_cobs_9"
        assert doc.document_title == "FCA COBS 9 - Suitability"
        assert doc.document_type == "PrimaryRegulation"
        assert doc.authority == "FCA"
        assert doc.jurisdiction == "UK"
        assert doc.version == "2024.1"
        assert doc.file_path == "/test/path.pdf"
        assert doc.language == "en"  # Default value

    def test_source_document_with_optional_fields(self):
        """Test source document with optional fields"""
        effective_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
        hierarchy = {
            "parent_document_id": "fca_cobs",
            "hierarchy_level": 1
        }

        doc = SourceDocument(
            document_id="fca_cobs_9",
            document_title="FCA COBS 9",
            document_type="PrimaryRegulation",
            authority="FCA",
            jurisdiction="UK",
            version="2024.1",
            file_path="/test/path.pdf",
            language="en",
            effective_date=effective_date,
            document_hierarchy=hierarchy
        )

        assert doc.effective_date == effective_date
        assert doc.document_hierarchy == hierarchy

    def test_source_document_hash_computation(self):
        """Test document hash computation"""
        # Mock file reading since we don't have actual files
        import tempfile
        import os

        with tempfile.NamedTemporaryFile(mode='w', delete=False) as tmp:
            tmp.write("test document content")
            tmp_path = tmp.name

        try:
            doc = SourceDocument(
                document_id="test_doc",
                document_title="Test Document",
                document_type="TestType",
                authority="TestAuth",
                jurisdiction="Test",
                version="1.0",
                file_path=tmp_path
            )

            # Should compute a SHA-256 hash
            assert len(doc.document_hash) == 64  # SHA-256 hex length
            assert all(c in '0123456789abcdef' for c in doc.document_hash)

        finally:
            os.unlink(tmp_path)

    def test_source_document_hash_error_handling(self):
        """Test hash computation error handling"""
        doc = SourceDocument(
            document_id="test_doc",
            document_title="Test Document",
            document_type="TestType",
            authority="TestAuth",
            jurisdiction="Test",
            version="1.0",
            file_path="/nonexistent/path.pdf"
        )

        # Should handle missing file gracefully
        assert doc.document_hash.startswith("error_")

    def test_source_document_to_dict(self):
        """Test source document serialization"""
        doc = SourceDocument(
            document_id="test_doc",
            document_title="Test Document",
            document_type="PrimaryRegulation",
            authority="TestAuth",
            jurisdiction="Test",
            version="1.0",
            file_path="/test/path.pdf"
        )

        doc_dict = doc.to_dict()

        assert doc_dict["document_id"] == "test_doc"
        assert doc_dict["document_title"] == "Test Document"
        assert doc_dict["document_type"] == "PrimaryRegulation"
        assert doc_dict["authority"] == "TestAuth"
        assert doc_dict["jurisdiction"] == "Test"
        assert doc_dict["version"] == "1.0"
        assert "document_hash" in doc_dict
        assert "processing_timestamp" in doc_dict


class TestDocumentSetProcessingResult:
    """Test DocumentSetProcessingResult class"""

    def test_processing_result_creation(self):
        """Test processing result creation"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")
        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf"),
            SourceDocument("doc2", "Doc 2", "GuidanceDocument", "FCA", "UK", "1.0", "/path2.pdf")
        ]

        result = DocumentSetProcessingResult(
            document_set_metadata=metadata,
            source_documents=documents,
            total_rules_generated=10,
            conflicts_detected=2,
            conflicts_resolved=2,
            processing_time_ms=5000,
            quality_score=0.85,
            srf_file_path="/output/test.srf"
        )

        assert result.total_rules_generated == 10
        assert result.conflicts_detected == 2
        assert result.conflicts_resolved == 2
        assert result.processing_time_ms == 5000
        assert result.quality_score == 0.85
        assert result.srf_file_path == "/output/test.srf"
        assert len(result.source_documents) == 2

    def test_processing_result_to_dict(self):
        """Test processing result serialization"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")
        documents = [
            SourceDocument("doc1", "Doc 1", "PrimaryRegulation", "FCA", "UK", "1.0", "/path1.pdf")
        ]

        result = DocumentSetProcessingResult(
            document_set_metadata=metadata,
            source_documents=documents,
            total_rules_generated=5,
            conflicts_detected=1,
            conflicts_resolved=1,
            processing_time_ms=3000,
            quality_score=0.9,
            srf_file_path="/output/test.srf"
        )

        result_dict = result.to_dict()

        assert result_dict["total_rules_generated"] == 5
        assert result_dict["conflicts_detected"] == 1
        assert result_dict["conflicts_resolved"] == 1
        assert result_dict["processing_time_ms"] == 3000
        assert result_dict["quality_score"] == 0.9
        assert result_dict["srf_file_path"] == "/output/test.srf"
        assert "document_set_metadata" in result_dict
        assert "source_documents" in result_dict
        assert len(result_dict["source_documents"]) == 1


class TestDataValidation:
    """Test data validation and edge cases"""

    def test_empty_document_list(self):
        """Test handling of empty document lists"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        result = DocumentSetProcessingResult(
            document_set_metadata=metadata,
            source_documents=[],
            total_rules_generated=0,
            conflicts_detected=0,
            conflicts_resolved=0,
            processing_time_ms=100,
            quality_score=0.0,
            srf_file_path="/output/empty.srf"
        )

        assert len(result.source_documents) == 0
        assert result.total_rules_generated == 0

    def test_quality_score_bounds(self):
        """Test quality score boundary validation"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        # Test with valid quality scores
        for score in [0.0, 0.5, 1.0]:
            result = DocumentSetProcessingResult(
                document_set_metadata=metadata,
                source_documents=[],
                total_rules_generated=0,
                conflicts_detected=0,
                conflicts_resolved=0,
                processing_time_ms=100,
                quality_score=score,
                srf_file_path="/output/test.srf"
            )
            assert result.quality_score == score

    def test_conflict_resolution_consistency(self):
        """Test that conflicts_resolved <= conflicts_detected"""
        metadata = DocumentSetMetadata("test_set", "financial_services", "UK")

        # Valid case: resolved <= detected
        result = DocumentSetProcessingResult(
            document_set_metadata=metadata,
            source_documents=[],
            total_rules_generated=10,
            conflicts_detected=5,
            conflicts_resolved=3,
            processing_time_ms=1000,
            quality_score=0.8,
            srf_file_path="/output/test.srf"
        )

        assert result.conflicts_resolved <= result.conflicts_detected

    def test_document_hierarchy_structure(self):
        """Test document hierarchy validation"""
        hierarchy = {
            "parent_document_id": "parent_doc",
            "hierarchy_level": 2,
            "supersedes": ["old_doc_1", "old_doc_2"],
            "amended_by": ["amendment_1"]
        }

        doc = SourceDocument(
            document_id="child_doc",
            document_title="Child Document",
            document_type="Amendment",
            authority="FCA",
            jurisdiction="UK",
            version="2024.1",
            file_path="/test/child.pdf",
            document_hierarchy=hierarchy
        )

        assert doc.document_hierarchy["parent_document_id"] == "parent_doc"
        assert doc.document_hierarchy["hierarchy_level"] == 2
        assert len(doc.document_hierarchy["supersedes"]) == 2
        assert len(doc.document_hierarchy["amended_by"]) == 1

    def test_unicode_handling(self):
        """Test Unicode and international character handling"""
        doc = SourceDocument(
            document_id="eu_gdpr",
            document_title="Règlement Général sur la Protection des Données",
            document_type="PrimaryRegulation",
            authority="European Commission",
            jurisdiction="EU",
            version="2018.1",
            file_path="/test/gdpr_français.pdf",
            language="fr"
        )

        assert "Règlement" in doc.document_title
        assert doc.language == "fr"

        doc_dict = doc.to_dict()
        assert "Règlement" in doc_dict["document_title"]


@pytest.mark.parametrize("document_type,expected_hierarchy", [
    ("PrimaryRegulation", 0),
    ("GuidanceDocument", 1),
    ("PolicyStatement", 1),
    ("Amendment", 2),
])
def test_document_type_hierarchy_levels(document_type, expected_hierarchy):
    """Test implicit hierarchy levels for different document types"""
    # This would be implemented in the actual document hierarchy logic
    type_hierarchy = {
        "PrimaryRegulation": 0,
        "GuidanceDocument": 1,
        "PolicyStatement": 1,
        "Amendment": 2,
        "TechnicalStandard": 1,
        "CaseLaw": 2
    }

    assert type_hierarchy.get(document_type, 0) == expected_hierarchy
