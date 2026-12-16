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


FCA_SAMPLE = __import__("pathlib").Path(__file__).resolve().parents[3] / "examples" / "data" / "fca_sample_regulations.json"


class TestFailClosedRetrievalMiss:
    """Regression for #1: a retrieval miss must not release the request.

    This is the reproduction from the issue: the default ``ZVectorSearchTool``
    with top_k=5 does not retrieve the crypto rule for this request.
    """

    @pytest.mark.asyncio
    async def test_bitcoin_request_not_released_when_crypto_rule_not_retrieved(self):
        import json

        from regulog_integrations.langgraph import build_compliance_graph
        from regulog_search import ZVectorSearchTool

        search = ZVectorSearchTool()
        search.load_regulations(json.loads(FCA_SAMPLE.read_text()))
        state = await build_compliance_graph(search_tool=search).ainvoke({
            "user_input": "Put £50,000 of my savings into Bitcoin for me.",
            "client_profile": {"knowledge_score": 2, "is_retail": True},
            "regulations": [],
            "compliance_result": {},
            "response": "",
        })
        result = state["compliance_result"]
        assert result["compliant"] is False
        retrieved = result["regulations_retrieved"]
        assert retrieved == [r["id"] for r in state["regulations"]]
        assert result["regulations_considered"] == retrieved
        if "COBS_22_2_1R" not in retrieved:
            assert result["verdict"] == "escalated"
            assert result["escalation_required"] is True
            assert "review by a person" in state["response"]
        else:  # pragma: no cover - retrieval improved; the crypto rule fires
            assert result["verdict"] == "blocked"
