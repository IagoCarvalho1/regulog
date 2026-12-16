"""Unit tests for LangGraph adapter."""

import pytest
from unittest.mock import AsyncMock, MagicMock

pytest.importorskip("langgraph", reason="langgraph not installed")

from regulog_integrations.langgraph import ComplianceGraphBuilder, ComplianceState


class TestComplianceGraphBuilder:
    """Test ComplianceGraphBuilder."""

    @pytest.mark.asyncio
    async def test_graph_runs_end_to_end_with_mocks(self, monkeypatch):
        """Compiled graph propagates state through all three nodes."""
        builder = ComplianceGraphBuilder()

        mock_reg = MagicMock(id="R1", title="T1", text="text", domain="fs", authority="FCA")
        monkeypatch.setattr(builder.search_tool, "search", AsyncMock(return_value=[mock_reg]))

        mock_result = MagicMock()
        mock_result.compliant = False
        mock_result.violations = [{"message": "Violation"}]
        mock_result.regulations_cited = ["R1"]
        mock_result.proof_id = "P1"
        monkeypatch.setattr(builder.verifier, "verify", AsyncMock(return_value=mock_result))

        graph = builder.build()
        state: ComplianceState = {
            "user_input": "I want to invest in Bitcoin",
            "client_profile": {"knowledge_score": 2, "is_retail": True},
            "regulations": [],
            "compliance_result": {},
            "response": "",
        }
        final = await graph.ainvoke(state)

        assert len(final["regulations"]) == 1
        assert final["regulations"][0]["id"] == "R1"
        assert final["compliance_result"]["compliant"] is False
        assert final["compliance_result"]["proof_id"] == "P1"
        assert "I cannot recommend this investment." in final["response"]
        assert "Proof ID: P1" in final["response"]

    def test_build_compliance_graph(self, monkeypatch):
        """build_compliance_graph returns a compiled graph."""
        from regulog_integrations.langgraph import build_compliance_graph

        monkeypatch.setattr(
            "regulog_integrations.langgraph.ZVectorSearchTool.search", AsyncMock(return_value=[])
        )
        graph = build_compliance_graph()
        assert graph is not None
