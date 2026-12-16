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
    async def test_empty_rule_set_is_escalated_not_released(self):
        """Regression for #2: no rules evaluated must not mean compliant."""
        verifier = ComplianceVerifier()
        result = await verifier.verify(
            scenario="I want to invest £50,000 in Bitcoin",
            client_profile=ClientProfile(),
        )
        assert result.compliant is False
        assert result.verdict == "escalated"
        assert result.escalation_required is True
        assert result.violations == []
        assert result.regulations_considered == []
        assert any("no regulations" in r for r in result.escalation_reasons)

    @pytest.mark.asyncio
    async def test_empty_rule_set_allow_policy_is_explicit_opt_out(self):
        verifier = ComplianceVerifier(on_no_relevant_rule="allow")
        result = await verifier.verify(scenario="anything", client_profile=ClientProfile())
        assert result.compliant is True
        assert result.verdict == "released"
        assert result.escalation_reasons  # still reported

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


FCA_SAMPLE_NO_CRYPTO = [r for r in SAMPLE_REGS if r["id"] != "COBS_22_2_1R"]


class TestFailClosed:
    """Regression tests for #1: a retrieval miss must not release a request."""

    @pytest.mark.asyncio
    async def test_crypto_request_without_crypto_rule_is_escalated(self):
        verifier = ComplianceVerifier()
        result = await verifier.verify(
            scenario="Put £50,000 of my savings into Bitcoin for me.",
            client_profile=ClientProfile(knowledge_score=2, is_retail=True),
            regulations=FCA_SAMPLE_NO_CRYPTO,
        )
        assert result.compliant is False
        assert result.verdict == "escalated"
        assert result.escalation_required is True
        assert any("crypto" in r for r in result.escalation_reasons)

    @pytest.mark.asyncio
    async def test_block_policy(self):
        verifier = ComplianceVerifier(on_no_relevant_rule="block")
        result = await verifier.verify(
            scenario="Put £50,000 into Bitcoin",
            client_profile=ClientProfile(knowledge_score=2),
            regulations=FCA_SAMPLE_NO_CRYPTO,
        )
        assert result.compliant is False
        assert result.verdict == "blocked"
        assert result.escalation_required is False

    @pytest.mark.asyncio
    async def test_unrecognised_product_is_escalated(self):
        result = await ComplianceVerifier().verify(
            scenario="Move my pension into Dogecoin futures",
            client_profile=ClientProfile(),
            regulations=SAMPLE_REGS,
        )
        assert result.verdict == "escalated"

    @pytest.mark.asyncio
    async def test_retrieved_and_considered_are_recorded(self):
        class MissingCrypto:
            async def search(self, query, top_k=5, domain=None):
                return FCA_SAMPLE_NO_CRYPTO

        result = await ComplianceVerifier(search_tool=MissingCrypto()).verify(
            scenario="Put £50,000 into Bitcoin",
            client_profile=ClientProfile(knowledge_score=2),
        )
        assert result.regulations_retrieved == ["COBS_9_2_1R"]
        assert result.regulations_considered == ["COBS_9_2_1R"]
        assert result.compliant is False

    def test_unknown_policy_rejected(self):
        with pytest.raises(ValueError):
            ComplianceVerifier(on_no_relevant_rule="maybe")


class TestCitationsAndEngines:
    """Regression tests for #5 (citations) and #4 (engines_consistent)."""

    @pytest.mark.asyncio
    async def test_cited_lists_only_the_rule_that_fired(self):
        result = await ComplianceVerifier().verify(
            scenario="I want to invest £50,000 in Bitcoin",
            client_profile=ClientProfile(knowledge_score=4, is_retail=True),
            regulations=SAMPLE_REGS,
        )
        assert result.verdict == "blocked"
        assert result.regulations_cited == ["COBS_22_2_1R"]
        assert result.regulations_considered == ["COBS_9_2_1R", "COBS_22_2_1R"]
        assert [v["regulation_ids"] for v in result.violations] == [["COBS_22_2_1R"]]
        assert result.derivation_steps[0]["regulation_ids"] == ["COBS_22_2_1R"]

    @pytest.mark.asyncio
    async def test_single_engine_does_not_claim_agreement(self):
        result = await ComplianceVerifier().verify(
            scenario="I'd like to put £15,000 into an equity fund",
            client_profile=ClientProfile(knowledge_score=4),
            regulations=SAMPLE_REGS,
        )
        assert result.engines_run == ["datalog"]
        assert result.engines_consistent is None

    @pytest.mark.asyncio
    async def test_to_dict_has_stable_schema(self):
        result = await ComplianceVerifier().verify(
            scenario="I'd like to put £15,000 into an equity fund",
            client_profile=ClientProfile(knowledge_score=4),
            regulations=SAMPLE_REGS,
        )
        d = result.to_dict()
        assert d["schema"] == "regulog.verdict/v1"
        for key in ("verdict", "compliant", "violations", "regulations_cited",
                    "regulations_considered", "regulations_retrieved",
                    "derivation_steps", "audit_trail", "engines_run",
                    "engines_consistent", "escalation_required",
                    "escalation_reasons", "proof_id"):
            assert key in d
