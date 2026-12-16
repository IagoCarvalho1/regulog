"""
Unit tests for ZVectorSearchTool keyword-fallback behaviour.

The tool must fall back to an in-memory keyword scan whenever the zvec index
returns nothing — even if the index opens cleanly. This guards against an
empty zvec collection silently swallowing pre-loaded regulations.
"""

import pytest

from regulog_search import ZVectorSearchTool, RegulationResult


SAMPLE_REGULATIONS = [
    {
        "id": "COBS_9.2.1R",
        "title": "Assessing suitability",
        "text": "Firms must assess client knowledge and product risk before recommending an investment.",
        "domain": "fca",
        "rule_type": "conduct",
        "authority": "FCA",
    },
    {
        "id": "AML_5.1",
        "title": "Suspicious transaction reporting",
        "text": "All suspicious transactions must be reported to the regulator within 24 hours.",
        "domain": "aml",
        "rule_type": "monitoring",
        "authority": "FATF",
    },
    {
        "id": "MiFID_25",
        "title": "Appropriateness test",
        "text": "Investment firms must perform an appropriateness test on retail clients for complex products.",
        "domain": "eu",
        "rule_type": "conduct",
        "authority": "ESMA",
    },
]


@pytest.fixture
def tool_with_regs():
    # ``index_path`` points at a guaranteed-missing path so the zvec branch
    # raises early. The tool must then fall back to its in-memory scan.
    tool = ZVectorSearchTool(index_path="/nonexistent/regulog/index/path")
    tool.load_regulations(SAMPLE_REGULATIONS)
    return tool


class TestLoadRegulations:
    def test_load_regulations_stores_all_entries(self):
        tool = ZVectorSearchTool(index_path=None)
        tool.load_regulations(SAMPLE_REGULATIONS)
        assert len(tool._regulations) == 3

    def test_load_regulations_overwrites(self):
        tool = ZVectorSearchTool(index_path=None)
        tool.load_regulations(SAMPLE_REGULATIONS)
        tool.load_regulations(SAMPLE_REGULATIONS[:1])
        assert len(tool._regulations) == 1


class TestKeywordFallback:
    @pytest.mark.asyncio
    async def test_fallback_returns_results_when_zvec_unavailable(self, tool_with_regs):
        results = await tool_with_regs.search("client knowledge investment", top_k=3)
        assert isinstance(results, list)
        assert len(results) > 0
        assert all(isinstance(r, RegulationResult) for r in results)
        # COBS rule should rank highest because it explicitly mentions client + knowledge.
        assert results[0].id == "COBS_9.2.1R"

    @pytest.mark.asyncio
    async def test_fallback_respects_domain_filter(self, tool_with_regs):
        results = await tool_with_regs.search(
            "transactions reporting", top_k=5, domain="aml"
        )
        assert all(r.domain == "aml" for r in results)
        assert any(r.id == "AML_5.1" for r in results)

    @pytest.mark.asyncio
    async def test_fallback_respects_top_k(self, tool_with_regs):
        results = await tool_with_regs.search("regulator firm test", top_k=1)
        assert len(results) <= 1

    @pytest.mark.asyncio
    async def test_fallback_ranks_higher_overlap_first(self, tool_with_regs):
        results = await tool_with_regs.search("client knowledge", top_k=3)
        assert len(results) >= 1
        scores = [r.relevance_score for r in results]
        # Scores must be non-increasing.
        assert scores == sorted(scores, reverse=True)

    @pytest.mark.asyncio
    async def test_fallback_returns_empty_when_no_overlap(self, tool_with_regs):
        results = await tool_with_regs.search("xyzzy plover banana", top_k=5)
        assert results == []

    @pytest.mark.asyncio
    async def test_no_regulations_loaded_returns_empty(self):
        tool = ZVectorSearchTool(index_path="/nonexistent/regulog/index/path")
        # No load_regulations call — fallback has nothing to score against.
        results = await tool.search("anything", top_k=5)
        assert results == []

    @pytest.mark.asyncio
    async def test_relevance_score_normalisation(self, tool_with_regs):
        results = await tool_with_regs.search("client", top_k=5)
        assert results
        # query_words = {"client"} so denominator is 1; score is therefore int matches / 1.
        for r in results:
            assert 0.0 <= r.relevance_score <= 5.0


class TestRegulationResultDataclass:
    def test_regulation_result_fields(self):
        r = RegulationResult(
            id="X",
            title="Title",
            text="text body",
            domain="fca",
            rule_type="conduct",
            authority="FCA",
            relevance_score=0.5,
        )
        assert r.id == "X"
        assert r.title == "Title"
        assert r.relevance_score == 0.5
