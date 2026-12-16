"""Unit tests for LangChain adapter."""

import pytest
from unittest.mock import AsyncMock, MagicMock

pytest.importorskip("langchain", reason="langchain not installed")

from regulog_integrations.langchain import (
    RegulogComplianceTool,
    RegulogRegulationRetriever,
    RegulogDatalogExecutor,
    RegulogComplianceChain,
)


class TestRegulogComplianceTool:
    """Test RegulogComplianceTool."""

    @pytest.mark.asyncio
    async def test_compliance_tool_mock(self, monkeypatch):
        """Tool returns compliance result dict."""
        tool = RegulogComplianceTool()
        mock_result = MagicMock()
        mock_result.compliant = False
        mock_result.violations = [{"message": "Crypto not suitable for retail"}]
        mock_result.regulations_cited = ["COBS_10_2_1R"]
        mock_result.proof_id = "regulog-TEST-001"
        mock_result.verification_time_ms = 5

        monkeypatch.setattr(tool._verifier, "verify", AsyncMock(return_value=mock_result))

        result = await tool.ainvoke({
            "scenario": "I want to invest in Bitcoin",
            "client_profile": {"knowledge_score": 2, "is_retail": True},
        })
        assert result["compliant"] is False
        assert len(result["violations"]) > 0
        assert result["proof_id"] == "regulog-TEST-001"


class TestRegulogRegulationRetriever:
    """Test RegulogRegulationRetriever."""

    @pytest.mark.asyncio
    async def test_retriever_mock(self, monkeypatch):
        """Retriever returns regulation list."""
        tool = RegulogRegulationRetriever()
        mock_result = [
            MagicMock(id="COBS_9_2_1R", title="Suitability", text="...", domain="fs", rule_type="c", authority="FCA", relevance_score=0.95),
        ]
        monkeypatch.setattr(tool._search_tool, "search", AsyncMock(return_value=mock_result))

        result = await tool.ainvoke({"query": "suitability rules", "top_k": 3})
        assert len(result) == 1
        assert result[0]["id"] == "COBS_9_2_1R"


class TestRegulogDatalogExecutor:
    """Test RegulogDatalogExecutor."""

    def test_datalog_execution(self):
        """Executor runs Datalog and returns violations."""
        tool = RegulogDatalogExecutor()
        result = tool._run(
            datalog_code="violation_crypto(CLIENT) :- is_high_risk(true), is_retail(true).",
            facts=["is_high_risk(true)", "is_retail(true)"],
        )
        assert len(result["violations"]) > 0
        assert any("violation_crypto" in v["predicate"] for v in result["violations"])


class TestRegulogComplianceChain:
    """Test RegulogComplianceChain."""

    @pytest.mark.asyncio
    async def test_chain_runs(self, monkeypatch):
        """Chain runs retriever → verifier → formatter."""
        retriever = RegulogRegulationRetriever()
        verifier = RegulogComplianceTool()

        monkeypatch.setattr(
            retriever._search_tool, "search", AsyncMock(return_value=[])
        )
        mock_result = MagicMock()
        mock_result.compliant = True
        mock_result.violations = []
        mock_result.regulations_cited = ["COBS_9_2_1R"]
        mock_result.proof_id = "regulog-CHAIN-001"
        monkeypatch.setattr(verifier._verifier, "verify", AsyncMock(return_value=mock_result))

        chain = RegulogComplianceChain(retriever=retriever, verifier=verifier)
        result = await chain.arun({
            "scenario": "I want to invest in an equity fund",
            "client_profile": {"knowledge_score": 4, "is_retail": True},
        })
        assert "compliant" in result
        assert result["compliant"] is True
        assert "response" in result
