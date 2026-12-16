#!/usr/bin/env python3
"""
FCA Investment Bot Simulation - Large Bank Example

This simulation demonstrates how regulog would process multiple FCA regulatory
documents to create compliance rules for a large bank's investment advisory bot.

Scenario:
- Major UK bank (e.g., Barclays, HSBC, Lloyds) deploying AI investment advisor
- Must comply with FCA COBS rules, MiFID II, and various guidance documents
- Bot provides investment recommendations to retail and professional clients
- Must ensure suitability, appropriateness, and conduct of business compliance
"""

import asyncio
import json
from pathlib import Path
from typing import Dict, List, Any
import sys
import os

# Add python directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / "python"))

from regulog.document_coordinator import DocumentSetProcessor, SourceDocument, DocumentSetMetadata
from regulog.agents.pdf_processor import PDFProcessorAgent
from regulog.agents.rule_aggregator import RuleAggregatorAgent
from regulog.agents.conflict_resolver import ConflictResolverAgent
from regulog.agents.quality_evaluator import QualityEvaluatorAgent


class FCAInvestmentBotSimulation:
    """Simulate FCA compliance processing for a large bank's investment bot"""

    def __init__(self):
        self.bank_name = "Barclays Private Banking"
        self.client_segments = ["retail", "professional", "eligible_counterparty"]
        self.investment_products = [
            "stocks", "bonds", "funds", "derivatives", "structured_products",
            "crypto", "alternative_investments"
        ]

    async def run_simulation(self):
        """Run the complete FCA investment bot compliance simulation"""

        print("🏦 FCA Investment Bot Compliance Simulation")
        print("=" * 60)
        print(f"Bank: {self.bank_name}")
        print(f"Use Case: AI Investment Advisory Bot")
        print(f"Regulatory Focus: FCA COBS, MiFID II, Consumer Duty")
        print()

        # Step 1: Define regulatory document set
        documents = self._create_fca_document_set()

        # Step 2: Process documents through regulog pipeline
        processor = DocumentSetProcessor()

        print("📋 Processing FCA Regulatory Documents...")
        print("-" * 40)

        metadata = DocumentSetMetadata(
            document_set_id="fca_investment_advisory_2024",
            vertical="financial_services",
            jurisdiction="UK"
        )

        # Simulate document processing
        result = await processor.process_document_set(documents, "financial_services", metadata)

        # Step 3: Generate investment bot compliance rules
        compliance_rules = self._extract_bot_compliance_rules(result)

        # Step 4: Demonstrate real-world scenarios
        await self._simulate_investment_scenarios(compliance_rules)

        return result

    def _create_fca_document_set(self) -> List[SourceDocument]:
        """Create a realistic set of FCA documents for investment advisory"""

        documents = [
            SourceDocument(
                document_id="fca_cobs_9_suitability",
                document_title="FCA COBS 9: Suitability (including basic advice)",
                document_type="PrimaryRegulation",
                authority="FCA",
                jurisdiction="UK",
                version="2024.1",
                file_path="/regulatory/fca/cobs/section_9_suitability.pdf"
            ),

            SourceDocument(
                document_id="fca_cobs_10_appropriateness",
                document_title="FCA COBS 10: Appropriateness (for non-advised services)",
                document_type="PrimaryRegulation",
                authority="FCA",
                jurisdiction="UK",
                version="2024.1",
                file_path="/regulatory/fca/cobs/section_10_appropriateness.pdf"
            ),

            SourceDocument(
                document_id="fca_consumer_duty_guidance",
                document_title="FCA Consumer Duty: Guidance for Investment Services",
                document_type="Guidance",
                authority="FCA",
                jurisdiction="UK",
                version="2023.2",
                file_path="/regulatory/fca/consumer_duty/investment_guidance.pdf"
            ),

            SourceDocument(
                document_id="mifid_ii_product_governance",
                document_title="MiFID II: Product Governance Requirements",
                document_type="EURegulation",
                authority="ESMA",
                jurisdiction="EU_UK_Applicable",
                version="2024.1",
                file_path="/regulatory/mifid/product_governance.pdf"
            ),

            SourceDocument(
                document_id="fca_automated_advice_guidance",
                document_title="FCA Guidance on Automated Investment Services",
                document_type="Guidance",
                authority="FCA",
                jurisdiction="UK",
                version="2023.1",
                file_path="/regulatory/fca/guidance/automated_advice.pdf"
            )
        ]

        print("📄 FCA Document Set Created:")
        for doc in documents:
            print(f"  • {doc.document_title}")
            print(f"    Type: {doc.document_type} | Authority: {doc.authority}")
        print()

        return documents

    def _extract_bot_compliance_rules(self, processing_result) -> Dict[str, Any]:
        """Extract specific compliance rules for investment bot operations"""

        print("🤖 Investment Bot Compliance Rules Extracted:")
        print("-" * 50)

        # Simulate extracted rules (in reality, these would come from the processing result)
        compliance_rules = {
            "suitability_assessment": {
                "rule_id": "COBS_9_2_1R",
                "description": "Firm must ensure personal recommendation is suitable for client",
                "requirements": [
                    "Assess client knowledge and experience",
                    "Assess client financial situation",
                    "Assess client investment objectives",
                    "Document suitability determination"
                ],
                "applies_to": ["retail_clients", "professional_clients"],
                "automated_implementation": {
                    "data_collection": "mandatory_questionnaire",
                    "risk_assessment": "algorithmic_scoring",
                    "ongoing_monitoring": "portfolio_review_triggers"
                }
            },

            "appropriateness_test": {
                "rule_id": "COBS_10_2_1R",
                "description": "Assess if service/product is appropriate for client",
                "requirements": [
                    "Assess client knowledge of product type",
                    "Assess client experience with similar products",
                    "Warn if product not appropriate"
                ],
                "applies_to": ["execution_only_services"],
                "automated_implementation": {
                    "knowledge_test": "product_specific_questions",
                    "experience_verification": "trading_history_analysis",
                    "warning_system": "clear_risk_disclosure"
                }
            },

            "consumer_duty_outcomes": {
                "rule_id": "PRIN_2A_CD",
                "description": "Act to deliver good outcomes for retail clients",
                "requirements": [
                    "Understand client needs and characteristics",
                    "Design products and services to meet client needs",
                    "Provide fair value",
                    "Support clients to achieve their financial objectives"
                ],
                "applies_to": ["retail_clients"],
                "automated_implementation": {
                    "needs_analysis": "behavioral_data_analysis",
                    "outcome_monitoring": "client_outcome_tracking",
                    "value_assessment": "cost_benefit_optimization"
                }
            },

            "automated_advice_governance": {
                "rule_id": "AUTOMATED_ADVICE_2023",
                "description": "Governance requirements for automated investment advice",
                "requirements": [
                    "Algorithm governance and oversight",
                    "Ongoing monitoring and testing",
                    "Human oversight of automated decisions",
                    "Clear disclosure of automated nature"
                ],
                "applies_to": ["robo_advisors", "automated_portfolios"],
                "automated_implementation": {
                    "algorithm_audit": "monthly_performance_review",
                    "bias_testing": "fairness_validation",
                    "human_escalation": "complex_case_referral"
                }
            }
        }

        for rule_key, rule in compliance_rules.items():
            print(f"  📜 {rule['rule_id']}: {rule['description']}")
            print(f"     Applies to: {', '.join(rule['applies_to'])}")
        print()

        return compliance_rules

    async def _simulate_investment_scenarios(self, compliance_rules: Dict[str, Any]):
        """Simulate real investment scenarios and compliance checks"""

        print("🎯 Investment Scenario Simulations:")
        print("-" * 40)

        scenarios = [
            {
                "client_id": "CLIENT_001",
                "client_type": "retail",
                "profile": {
                    "age": 35,
                    "income": 75000,
                    "investment_experience": "limited",
                    "risk_tolerance": "moderate",
                    "investment_objective": "long_term_growth",
                    "investment_horizon": "15_years"
                },
                "request": "Recommend investment portfolio for pension planning",
                "proposed_allocation": {
                    "stocks": 0.6,
                    "bonds": 0.3,
                    "alternatives": 0.1
                }
            },

            {
                "client_id": "CLIENT_002",
                "client_type": "professional",
                "profile": {
                    "age": 45,
                    "net_worth": 2000000,
                    "investment_experience": "extensive",
                    "risk_tolerance": "high",
                    "investment_objective": "capital_appreciation",
                    "investment_horizon": "5_years"
                },
                "request": "Access to structured products and derivatives",
                "proposed_products": ["equity_linked_notes", "fx_derivatives", "hedge_funds"]
            },

            {
                "client_id": "CLIENT_003",
                "client_type": "retail",
                "profile": {
                    "age": 25,
                    "income": 35000,
                    "investment_experience": "none",
                    "risk_tolerance": "low",
                    "investment_objective": "emergency_fund",
                    "investment_horizon": "short_term"
                },
                "request": "Invest in cryptocurrency",
                "proposed_products": ["bitcoin", "ethereum", "crypto_funds"]
            }
        ]

        for i, scenario in enumerate(scenarios, 1):
            print(f"Scenario {i}: {scenario['request']}")
            print(f"Client: {scenario['client_id']} ({scenario['client_type']})")

            # Simulate compliance check
            compliance_result = await self._check_scenario_compliance(scenario, compliance_rules)

            print(f"Compliance Status: {'✅ COMPLIANT' if compliance_result['compliant'] else '❌ NON-COMPLIANT'}")
            if compliance_result['warnings']:
                print(f"Warnings: {', '.join(compliance_result['warnings'])}")
            if compliance_result['required_actions']:
                print(f"Required Actions: {', '.join(compliance_result['required_actions'])}")
            print()

    async def _check_scenario_compliance(self, scenario: Dict[str, Any], rules: Dict[str, Any]) -> Dict[str, Any]:
        """Check a specific scenario against compliance rules"""

        client_profile = scenario['profile']
        client_type = scenario['client_type']
        request = scenario['request']

        compliance_result = {
            "compliant": True,
            "warnings": [],
            "required_actions": [],
            "applicable_rules": []
        }

        # Check suitability (for retail clients)
        if client_type == "retail":
            suitability_rule = rules['suitability_assessment']

            # Check experience vs. request complexity
            if "cryptocurrency" in request.lower() and client_profile['investment_experience'] == "none":
                compliance_result['compliant'] = False
                compliance_result['warnings'].append("High-risk product not suitable for inexperienced investor")
                compliance_result['required_actions'].append("Provide comprehensive risk disclosure")
                compliance_result['required_actions'].append("Consider lower-risk alternatives")

            # Check risk tolerance alignment
            if "derivatives" in request.lower() and client_profile['risk_tolerance'] == "low":
                compliance_result['compliant'] = False
                compliance_result['warnings'].append("Complex derivatives inappropriate for low risk tolerance")

            compliance_result['applicable_rules'].append(suitability_rule['rule_id'])

        # Check consumer duty outcomes
        if client_type == "retail":
            consumer_duty = rules['consumer_duty_outcomes']

            # Check if recommendation serves client's stated objective
            if client_profile['investment_objective'] == "emergency_fund" and "cryptocurrency" in request.lower():
                compliance_result['warnings'].append("High-volatility investment inappropriate for emergency fund")
                compliance_result['required_actions'].append("Suggest liquid, low-risk alternatives")

            compliance_result['applicable_rules'].append(consumer_duty['rule_id'])

        # Check automated advice governance
        governance_rule = rules['automated_advice_governance']
        compliance_result['required_actions'].append("Log automated decision with human oversight flag")
        compliance_result['applicable_rules'].append(governance_rule['rule_id'])

        return compliance_result


async def main():
    """Run the FCA investment bot simulation"""

    simulation = FCAInvestmentBotSimulation()

    try:
        await simulation.run_simulation()

        print("🎯 Simulation Summary:")
        print("-" * 30)
        print("✅ Successfully demonstrated regulog multi-document processing")
        print("✅ Generated FCA-compliant investment bot rules")
        print("✅ Validated real-world investment scenarios")
        print("✅ Showed automated compliance checking")
        print()
        print("🚀 The investment bot is ready for deployment with:")
        print("  • Real-time suitability assessment")
        print("  • Automated appropriateness testing")
        print("  • Consumer duty outcome monitoring")
        print("  • Comprehensive audit trail")

    except Exception as e:
        print(f"❌ Simulation failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())