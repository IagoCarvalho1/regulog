"""
Unit tests for PDFProcessorAgent alignment and deterministic extraction behavior.
"""

import asyncio

from regulog_pipeline.agents.pdf_processor import PDFProcessorAgent


class TestPDFProcessorAlignment:
    def test_extract_pdf_text_fallback_for_missing_file(self):
        agent = PDFProcessorAgent("pdf_processor")

        text = asyncio.run(agent._extract_pdf_text("/tmp/not-a-real-file.pdf"))

        assert "FALLBACK SAMPLE TEXT" in text
        assert "/tmp/not-a-real-file.pdf" in text

    def test_extract_rules_deterministic_assigns_page_and_type(self):
        agent = PDFProcessorAgent("pdf_processor")
        sample = (
            "2.1 A firm must log every execution request. "
            "2.2 A firm must not share raw personal data. "
            "2.3 A firm may share anonymized analytics."
        )

        rules = agent._extract_rules_deterministic(sample, {"document_id": "sample"})

        assert len(rules) >= 3
        assert all(rule.get("page_number") == 1 for rule in rules)
        assert {"obligation", "prohibition", "permission"}.issubset(
            {rule["rule_type"] for rule in rules}
        )
