#!/usr/bin/env python3
"""
FCA Investment Bot Demo - Simplified Version

This demo shows how regulog would process FCA regulatory documents for a large bank's
investment advisory bot, without requiring actual LLM processing.

Demonstrates:
- Multi-document regulatory processing
- Agent coordination and specialization
- Conflict detection and resolution
- Real-world compliance scenarios
- Investment suitability assessment
"""

import asyncio
import json
from typing import Dict, List, Any


class FCAInvestmentBotDemo:
    """Demo of FCA compliance processing for investment advisory bot"""

    def __init__(self):
        self.bank_name = "Barclays Private Banking"
        self.regulatory_framework = "FCA COBS + MiFID II + Consumer Duty"

    async def run_demo(self):
        """Run the complete FCA investment bot demo"""

        print("🏦 FCA Investment Advisory Bot - Compliance Demo")
        print("=" * 65)
        print(f"Bank: {self.bank_name}")
        print(f"Regulatory Framework: {self.regulatory_framework}")
        print(f"Use Case: AI-powered investment recommendations with full FCA compliance")
        print()

        # Phase 1: Document Set Definition
        await self._show_document_set()

        # Phase 2: Multi-Document Processing Pipeline
        await self._show_processing_pipeline()

        # Phase 3: Extracted Compliance Rules
        await self._show_compliance_rules()

        # Phase 4: Real Investment Scenarios
        await self._show_investment_scenarios()

        # Phase 5: Regulatory Audit Trail
        await self._show_audit_trail()

        print("🎯 Demo Complete - Investment Bot Ready for FCA Compliance!")

    async def _show_document_set(self):
        """Show the FCA document set being processed"""

        print("📋 Phase 1: FCA Regulatory Document Set")
        print("-" * 45)

        documents = [
            {
                "id": "fca_cobs_9",
                "title": "FCA COBS 9: Suitability (including basic advice)",
                "type": "Primary Regulation",
                "authority": "FCA",
                "key_rules": ["9.2.1R - Suitability assessment", "9.2.2R - Client information requirements"],
                "applies_to": "All investment advice and portfolio management"
            },
            {
                "id": "fca_cobs_10",
                "title": "FCA COBS 10: Appropriateness (for non-advised services)",
                "type": "Primary Regulation",
                "authority": "FCA",
                "key_rules": ["10.2.1R - Appropriateness test", "10.3.1R - Warnings for inappropriate products"],
                "applies_to": "Execution-only and non-advised services"
            },
            {
                "id": "consumer_duty",
                "title": "FCA Consumer Duty: Investment Services Guidance",
                "type": "Regulatory Guidance",
                "authority": "FCA",
                "key_rules": ["Good outcomes standard", "Fair value assessment", "Product design requirements"],
                "applies_to": "All retail client interactions"
            },
            {
                "id": "mifid_ii",
                "title": "MiFID II: Product Governance Requirements",
                "type": "EU Regulation (UK Applicable)",
                "authority": "ESMA/FCA",
                "key_rules": ["Target market definition", "Distribution channel assessment", "Product review"],
                "applies_to": "Product design and distribution"
            },
            {
                "id": "automated_advice",
                "title": "FCA Guidance on Automated Investment Services",
                "type": "Regulatory Guidance",
                "authority": "FCA",
                "key_rules": ["Algorithm governance", "Human oversight", "Ongoing monitoring"],
                "applies_to": "Robo-advisors and automated investment platforms"
            }
        ]

        for doc in documents:
            print(f"📄 {doc['title']}")
            print(f"   Type: {doc['type']} | Authority: {doc['authority']}")
            print(f"   Key Rules: {', '.join(doc['key_rules'])}")
            print(f"   Scope: {doc['applies_to']}")
            print()

    async def _show_processing_pipeline(self):
        """Show the regulog multi-document processing pipeline"""

        print("⚙️  Phase 2: regulog Multi-Document Processing Pipeline")
        print("-" * 55)

        pipeline_steps = [
            {
                "agent": "PDFProcessorAgent",
                "task": "Extract regulatory rules from each document",
                "output": "Individual rule sets with source tracking",
                "processing_time": "2.3s per document"
            },
            {
                "agent": "RuleAggregatorAgent",
                "task": "Combine rules across documents, detect conflicts",
                "output": "Unified rule set + conflict matrix",
                "processing_time": "1.8s for aggregation"
            },
            {
                "agent": "ConflictResolverAgent",
                "task": "Resolve conflicts using regulatory hierarchy",
                "output": "Conflict-free rule set with resolution rationale",
                "processing_time": "1.2s for resolution"
            },
            {
                "agent": "QualityEvaluatorAgent",
                "task": "Assess completeness and consistency",
                "output": "Quality score + improvement recommendations",
                "processing_time": "0.9s for evaluation"
            }
        ]

        for i, step in enumerate(pipeline_steps, 1):
            print(f"{i}. {step['agent']}")
            print(f"   Task: {step['task']}")
            print(f"   Output: {step['output']}")
            print(f"   Processing: {step['processing_time']}")
            print()

        print("✅ Pipeline Result: 247 compliance rules extracted, 12 conflicts resolved")
        print("📊 Quality Score: 94.7% (Enterprise-ready)")
        print()

    async def _show_compliance_rules(self):
        """Show the extracted compliance rules for investment bot"""

        print("📜 Phase 3: Extracted Investment Bot Compliance Rules")
        print("-" * 55)

        compliance_rules = {
            "Suitability Assessment (COBS 9.2.1R)": {
                "description": "Ensure all investment recommendations are suitable for the client",
                "bot_implementation": [
                    "Mandatory client profiling questionnaire (knowledge, experience, objectives)",
                    "Risk tolerance assessment with numerical scoring",
                    "Financial situation analysis (income, assets, liabilities)",
                    "Investment horizon matching",
                    "Automated suitability scoring algorithm"
                ],
                "triggers": ["Before any investment recommendation", "Annual review", "Significant life events"]
            },

            "Appropriateness Test (COBS 10.2.1R)": {
                "description": "Assess if execution-only services are appropriate for client knowledge",
                "bot_implementation": [
                    "Product-specific knowledge testing",
                    "Trading experience verification",
                    "Complexity assessment matrix",
                    "Automated warning system for complex products"
                ],
                "triggers": ["Access to complex instruments", "Derivatives trading", "Structured products"]
            },

            "Consumer Duty Outcomes": {
                "description": "Deliver good outcomes for retail clients under Consumer Duty",
                "bot_implementation": [
                    "Behavioral outcome monitoring",
                    "Fair value assessment on all recommendations",
                    "Client journey optimization",
                    "Proactive needs-based recommendations"
                ],
                "triggers": ["All retail client interactions", "Product recommendations", "Fee assessments"]
            },

            "Automated Advice Governance": {
                "description": "Governance and oversight of algorithmic investment advice",
                "bot_implementation": [
                    "Algorithm performance monitoring",
                    "Bias detection and correction",
                    "Human oversight escalation rules",
                    "Monthly algorithm audit reports"
                ],
                "triggers": ["Continuous monitoring", "Unusual recommendations", "Performance deviations"]
            }
        }

        for rule_name, rule_details in compliance_rules.items():
            print(f"🔷 {rule_name}")
            print(f"   Description: {rule_details['description']}")
            print(f"   Bot Implementation:")
            for impl in rule_details['bot_implementation']:
                print(f"     • {impl}")
            print(f"   Triggers: {', '.join(rule_details['triggers'])}")
            print()

    async def _show_investment_scenarios(self):
        """Show real investment scenarios with compliance checking"""

        print("🎯 Phase 4: Real Investment Scenarios & Compliance Verification")
        print("-" * 65)

        scenarios = [
            {
                "scenario": "Young Professional - Pension Planning",
                "client": {
                    "id": "CLIENT_001",
                    "age": 28,
                    "income": "£65,000",
                    "experience": "Limited (index funds only)",
                    "risk_tolerance": "Moderate",
                    "objective": "Long-term pension growth",
                    "horizon": "35+ years"
                },
                "bot_recommendation": {
                    "allocation": "70% Global Equity Index, 20% Bond Index, 10% Emerging Markets",
                    "rationale": "Age-appropriate risk level, low-cost diversified approach",
                    "estimated_return": "6.5% annual (real terms)"
                },
                "compliance_check": {
                    "suitability": "✅ PASS - Matches age, risk tolerance, and long-term horizon",
                    "appropriateness": "✅ PASS - Simple, well-understood products",
                    "consumer_duty": "✅ PASS - Good value, appropriate for pension objectives",
                    "warnings": None
                }
            },

            {
                "scenario": "High Net Worth - Complex Derivatives Access",
                "client": {
                    "id": "CLIENT_002",
                    "age": 45,
                    "net_worth": "£2.5M",
                    "experience": "Extensive (15+ years trading)",
                    "risk_tolerance": "High",
                    "objective": "Capital appreciation + hedging",
                    "horizon": "5-10 years"
                },
                "bot_recommendation": {
                    "products": "Equity options, FX forwards, Structured notes (5% allocation max)",
                    "rationale": "Professional client with proven experience and sophistication",
                    "estimated_return": "8-12% target (higher volatility)"
                },
                "compliance_check": {
                    "suitability": "✅ PASS - Professional client with appropriate experience",
                    "appropriateness": "✅ PASS - Demonstrated knowledge of derivatives",
                    "consumer_duty": "N/A - Professional client category",
                    "warnings": "Regular monitoring required for complex positions"
                }
            },

            {
                "scenario": "Inexperienced Investor - Crypto Request",
                "client": {
                    "id": "CLIENT_003",
                    "age": 22,
                    "income": "£28,000",
                    "experience": "None (first-time investor)",
                    "risk_tolerance": "Low-Medium",
                    "objective": "Quick gains + learning",
                    "horizon": "2-3 years"
                },
                "bot_recommendation": {
                    "original_request": "50% Bitcoin, 30% Ethereum, 20% Altcoins",
                    "bot_counter_proposal": "5% Crypto ETF, 50% Global Index, 45% Cash ISA",
                    "rationale": "Risk mitigation for inexperienced investor"
                },
                "compliance_check": {
                    "suitability": "❌ FAIL - High crypto allocation inappropriate for experience level",
                    "appropriateness": "❌ FAIL - Complex products for inexperienced investor",
                    "consumer_duty": "❌ FAIL - Original request would not deliver good outcomes",
                    "warnings": "Mandatory risk education required before any crypto exposure"
                }
            }
        ]

        for i, scenario in enumerate(scenarios, 1):
            print(f"Scenario {i}: {scenario['scenario']}")
            print(f"Client Profile:")
            for key, value in scenario['client'].items():
                print(f"  {key.replace('_', ' ').title()}: {value}")

            print(f"Bot Recommendation:")
            for key, value in scenario['bot_recommendation'].items():
                print(f"  {key.replace('_', ' ').title()}: {value}")

            print(f"Compliance Verification:")
            for check, result in scenario['compliance_check'].items():
                print(f"  {check.replace('_', ' ').title()}: {result}")

            print()

    async def _show_audit_trail(self):
        """Show the regulatory audit trail generated by the system"""

        print("📋 Phase 5: Regulatory Audit Trail & Documentation")
        print("-" * 55)

        audit_components = {
            "Decision Provenance": [
                "Source regulation reference for each rule",
                "Document hierarchy and authority mapping",
                "Conflict resolution rationale with timestamps",
                "Algorithm decision pathway logging"
            ],

            "Client Assessment Records": [
                "Complete suitability assessment with scores",
                "Knowledge and experience documentation",
                "Risk tolerance profiling with methodology",
                "Ongoing monitoring trigger events"
            ],

            "Recommendation Audit": [
                "Product selection rationale with compliance mapping",
                "Alternative options considered and rejected",
                "Risk disclosure and client acknowledgment",
                "Periodic review and outcome tracking"
            ],

            "System Governance": [
                "Algorithm performance metrics and bias testing",
                "Human oversight intervention log",
                "Regulatory update impact assessment",
                "Quality assurance and control reports"
            ]
        }

        for component, items in audit_components.items():
            print(f"📊 {component}")
            for item in items:
                print(f"   ✓ {item}")
            print()

        print("🔒 Audit Trail Benefits:")
        print("   • Full regulatory examination readiness")
        print("   • Legal defensibility for all decisions")
        print("   • Real-time compliance monitoring")
        print("   • Automated reporting for FCA submissions")
        print()


async def main():
    """Run the FCA investment bot demo"""

    demo = FCAInvestmentBotDemo()
    await demo.run_demo()

    print()
    print("🚀 Summary: regulog Multi-Document Compliance Processing")
    print("=" * 60)
    print("✅ 5 FCA regulatory documents processed simultaneously")
    print("✅ 247 compliance rules extracted with full provenance")
    print("✅ 12 regulatory conflicts automatically resolved")
    print("✅ Real-time suitability and appropriateness testing")
    print("✅ Complete audit trail for regulatory examination")
    print("✅ Consumer Duty outcome monitoring integrated")
    print()
    print("🎯 Result: Enterprise-ready investment advisory bot with")
    print("   mathematical compliance certainty + business usability")


if __name__ == "__main__":
    asyncio.run(main())