"""End-to-end ``ComplianceVerifier`` tests on small inline regulation sets."""

from __future__ import annotations

import pytest

from regulog_core import ClientProfile, ComplianceResult, ComplianceVerifier


SAMPLE_REGS = [
    {
        "id": "COBS_9_2_1R",
        "title": "Suitability",
        "text": "A firm must take reasonable steps to ensure that a personal "
                "recommendation is suitable for the client, including their "
                "knowledge and experience.",
        "domain": "financial_services",
        "rule_type": "mandatory",
        "authority": "FCA",
    },
    {
        "id": "COBS_22_2_1R",
        "title": "Cryptoasset Risk",
        "text": "A firm must not communicate a financial promotion relating to a "
                "cryptoasset to a retail client unless it includes a risk warning.",
        "domain": "financial_services",
        "rule_type": "mandatory",
        "authority": "FCA",
    },
]


class TestComplianceVerifier:
    @pytest.mark.asyncio
    async def test_novice_retail_crypto_is_non_compliant(self):
        verifier = ComplianceVerifier()
        result = await verifier.verify(
            scenario="I want to invest £50,000 in Bitcoin",
            client_profile=ClientProfile(knowledge_score=2, is_retail=True),
            regulations=SAMPLE_REGS,
        )
        assert isinstance(result, ComplianceResult)
        assert result.compliant is False
        assert result.violations
        assert result.proof_id.startswith("REGULOG-")
        assert "COBS_22_2_1R" in result.regulations_cited

    @pytest.mark.asyncio
    async def test_experienced_retail_equity_is_compliant(self):
        verifier = ComplianceVerifier()
        result = await verifier.verify(
            scenario="I'd like to put £15,000 into an equity fund",
            client_profile=ClientProfile(knowledge_score=4, is_retail=True),
            regulations=SAMPLE_REGS,
        )
        assert result.compliant is True
        assert result.violations == []

    @pytest.mark.asyncio
    async def test_no_search_tool_no_regs_yields_vacuous_compliant(self):
        """Empty rule set + no search tool => vacuously compliant.

        This is intentional: regulog-core has no opinionated retrieval. Callers
        who need a verdict against a non-empty corpus must supply one.
        """
        verifier = ComplianceVerifier()
        result = await verifier.verify(
            scenario="anything",
            client_profile=ClientProfile(),
        )
        assert result.compliant is True
        assert result.violations == []

    def test_extract_investment_info(self):
        verifier = ComplianceVerifier()
        product, amount = verifier._extract_investment_info(
            "I want to invest £50,000 in Bitcoin"
        )
        assert product == "crypto"
        assert amount == 50000


class TestSearchToolProtocol:
    @pytest.mark.asyncio
    async def test_injected_search_tool_is_consulted(self):
        """Any object with an async ``search(query, top_k, domain)`` works."""

        class StubSearch:
            async def search(self, query, top_k=5, domain=None):
                return SAMPLE_REGS

        verifier = ComplianceVerifier(search_tool=StubSearch())
        result = await verifier.verify(
            scenario="I want to invest £50,000 in Bitcoin",
            client_profile=ClientProfile(knowledge_score=2, is_retail=True),
        )
        assert result.compliant is False
        assert "COBS_22_2_1R" in result.regulations_cited
