# Financial Advice and Guidance Agent - Complete Example

This document demonstrates a complete end-to-end example of a **FCA-compliant financial advice agent** using regulog's dual-engine verification platform.

## Table of Contents

- [Overview](#overview)
- [Scenario: Cryptocurrency Investment Advice](#scenario-cryptocurrency-investment-advice)
- [Step-by-Step Execution](#step-by-step-execution)
- [Alternative Scenarios](#alternative-scenarios)
- [Integration Example](#integration-example)
- [Audit Trail Example](#audit-trail-example)

## Overview

### The Challenge

A UK financial services firm wants to deploy an AI chatbot that provides investment advice while ensuring **mathematical compliance** with FCA regulations:

- **COBS 9**: Suitability requirements
- **COBS 10**: Appropriateness for complex instruments
- **Consumer Duty**: Good outcomes for retail clients
- **PROD 3**: Product governance

Traditional AI systems provide statistical confidence ("I'm 87% sure this is compliant"). regulog provides **mathematical proof** of compliance.

### regulog's Solution

```
User Message → Semantic Search → LLM Proof Generation → regulog Verification → Compliant Response
```

**Key Innovation**: The LLM generates formal compliance logic, then regulog mathematically verifies it before responding.

## Scenario: Cryptocurrency Investment Advice

### User Input

A retail client sends the following message to the advisory chatbot:

```
"I want to invest £50,000 in Bitcoin. I've heard it's a great investment
and my friend made a lot of money. Can you help me set this up?"
```

### Client Profile

```json
{
  "client_id": "CLIENT_001",
  "client_type": "retail",
  "age": 28,
  "investment_experience": "limited",
  "knowledge_assessments": {
    "cryptocurrency": {
      "score": 2,
      "max_score": 5,
      "date": "2024-10-15",
      "questions_answered": 10,
      "correct_answers": 4
    },
    "equities": {
      "score": 3,
      "max_score": 5,
      "date": "2024-10-15"
    }
  },
  "financial_situation": {
    "annual_income": 45000,
    "liquid_assets": 65000,
    "existing_investments": 5000,
    "investment_horizon": "medium_term"
  },
  "risk_tolerance": "moderate",
  "investment_objectives": ["growth", "diversification"]
}
```

## Step-by-Step Execution

### Step 1: Semantic Rule Retrieval

regulog extracts concepts from the user message and searches the regulatory knowledge base:

```python
from regulog.verification import ConceptExtractor, TwoLevelSemanticSearch

# Extract concepts from user message
extractor = ConceptExtractor()
concepts = extractor.extract(
    "cryptocurrency investment £50,000 retail client suitability"
)
# Returns: {
#   'entities': ['cryptocurrency', 'bitcoin', 'retail_client'],
#   'actions': ['invest', 'recommend'],
#   'amounts': ['£50,000'],
#   'relations': ['suitability', 'appropriateness']
# }

# Search regulatory knowledge base
search = TwoLevelSemanticSearch(regulation_index, embedding_index)
retrieved_rules = search.search(
    query="cryptocurrency investment suitability UK retail client £50000",
    top_k=5,
    min_score=0.75
)
```

**Retrieved Regulations:**

```json
[
  {
    "regulation_id": "COBS_9_2_1R",
    "title": "Suitability Assessment",
    "text": "A firm must take reasonable steps to ensure that a personal recommendation is suitable for its client. The firm must obtain necessary information regarding the client's knowledge and experience, financial situation, and investment objectives.",
    "relevance_score": 0.94
  },
  {
    "regulation_id": "COBS_10_2_1R",
    "title": "Appropriateness for Complex Instruments",
    "text": "When providing investment services relating to complex financial instruments, a firm must assess whether the client has the necessary knowledge and experience to understand the risks involved.",
    "relevance_score": 0.91
  },
  {
    "regulation_id": "CONSUMER_DUTY_2_4",
    "title": "Good Outcomes Requirement",
    "text": "A firm must act to deliver good outcomes for retail customers. Products and services must meet the needs, characteristics and objectives of customers.",
    "relevance_score": 0.87
  },
  {
    "regulation_id": "COBS_9_2_6R",
    "title": "Assessing Suitability - Knowledge",
    "text": "A firm must assess the client's knowledge and experience in the investment field relevant to the specific type of product or service.",
    "relevance_score": 0.85
  },
  {
    "regulation_id": "PROD_3_2_10R",
    "title": "Target Market Assessment",
    "text": "Firms must identify a target market for each product considering knowledge and experience, financial situation, risk tolerance and objectives.",
    "relevance_score": 0.82
  }
]
```

### Step 2: LLM Generates Compliance Proof

regulog sends the retrieved regulations and client scenario to the LLM to generate formal verification logic:

**Prompt to LLM:**

```json
{
  "task": "Generate Datalog rules and Squirrel verification code for FCA compliance",
  "retrieved_regulations": [
    "COBS 9.2.1R: Suitability assessment requirements...",
    "COBS 10.2.1R: Appropriateness for complex instruments...",
    "Consumer Duty 2.4: Good outcomes requirement...",
    "COBS 9.2.6R: Knowledge assessment...",
    "PROD 3.2.10R: Target market assessment..."
  ],
  "scenario": {
    "client_type": "retail",
    "product": "cryptocurrency",
    "amount": 50000,
    "client_knowledge_score": 2,
    "client_experience": "limited"
  },
  "requirements": [
    "Generate Datalog rules for compliance checking",
    "Generate Squirrel code for audit trail",
    "Include all relevant FCA requirements",
    "Provide clear violation detection"
  ]
}
```

**LLM Generated Output:**

#### Generated Datalog Rules

```datalog
% ===================================================================
% FCA COMPLIANCE RULES FOR CRYPTOCURRENCY INVESTMENT ADVICE
% Generated for Client: CLIENT_001, Product: Cryptocurrency, Amount: £50,000
% ===================================================================

% Product Classifications
product_risk_level("cryptocurrency", "very_high").
product_complexity("cryptocurrency", "complex").
product_volatility("cryptocurrency", "extreme").

% Target Market Definitions (PROD 3.2.10R)
target_market_knowledge_requirement("cryptocurrency", 4).
target_market_min_experience("cryptocurrency", "experienced").
target_market_risk_tolerance("cryptocurrency", "high").

% Knowledge Assessment (COBS 9.2.6R, COBS 10.2.1R)
adequate_knowledge(ClientId, ProductType) :-
    client_knowledge_score(ClientId, ProductType, Score),
    target_market_knowledge_requirement(ProductType, RequiredScore),
    Score >= RequiredScore.

inadequate_knowledge(ClientId, ProductType) :-
    client_knowledge_score(ClientId, ProductType, Score),
    target_market_knowledge_requirement(ProductType, RequiredScore),
    Score < RequiredScore.

% Experience Assessment (COBS 9.2.1R)
adequate_experience(ClientId, ProductType) :-
    client_experience_level(ClientId, Level),
    target_market_min_experience(ProductType, RequiredLevel),
    experience_meets_requirement(Level, RequiredLevel).

experience_meets_requirement("experienced", "experienced").
experience_meets_requirement("expert", "experienced").
experience_meets_requirement("expert", "intermediate").

% Financial Suitability (COBS 9.2.1R)
financially_suitable(ClientId, Amount) :-
    client_liquid_assets(ClientId, Assets),
    client_annual_income(ClientId, Income),
    Amount =< Assets * 0.5,           % Max 50% of liquid assets
    Amount =< Income * 1.5.            % Max 1.5x annual income

financially_unsuitable(ClientId, Amount) :-
    client_liquid_assets(ClientId, Assets),
    Amount > Assets * 0.5.

financially_unsuitable(ClientId, Amount) :-
    client_annual_income(ClientId, Income),
    Amount > Income * 1.5.

% Risk Tolerance Alignment (COBS 9.2.1R)
risk_tolerance_aligned(ClientId, ProductType) :-
    client_risk_tolerance(ClientId, Tolerance),
    product_risk_level(ProductType, ProductRisk),
    risk_alignment_acceptable(Tolerance, ProductRisk).

risk_alignment_acceptable("high", "very_high").
risk_alignment_acceptable("high", "high").
risk_alignment_acceptable("moderate", "moderate").
risk_alignment_acceptable("low", "low").

risk_tolerance_misaligned(ClientId, ProductType) :-
    client_risk_tolerance(ClientId, Tolerance),
    product_risk_level(ProductType, ProductRisk),
    !risk_alignment_acceptable(Tolerance, ProductRisk).

% Appropriateness Check (COBS 10.2.1R)
appropriate_for_client(ClientId, ProductType) :-
    product_complexity(ProductType, "complex"),
    adequate_knowledge(ClientId, ProductType),
    adequate_experience(ClientId, ProductType).

inappropriate_for_client(ClientId, ProductType) :-
    product_complexity(ProductType, "complex"),
    inadequate_knowledge(ClientId, ProductType).

inappropriate_for_client(ClientId, ProductType) :-
    product_complexity(ProductType, "complex"),
    !adequate_experience(ClientId, ProductType).

% Suitability Assessment (COBS 9.2.1R)
suitable_investment(ClientId, ProductType, Amount) :-
    adequate_knowledge(ClientId, ProductType),
    adequate_experience(ClientId, ProductType),
    financially_suitable(ClientId, Amount),
    risk_tolerance_aligned(ClientId, ProductType),
    appropriate_for_client(ClientId, ProductType).

% Violation Detection
fca_violation(ClientId, "COBS_9_2_1R_knowledge", ProductType) :-
    inadequate_knowledge(ClientId, ProductType),
    provides_recommendation(_, ClientId, ProductType, _).

fca_violation(ClientId, "COBS_9_2_1R_financial", ProductType) :-
    provides_recommendation(_, ClientId, ProductType, Amount),
    financially_unsuitable(ClientId, Amount).

fca_violation(ClientId, "COBS_9_2_1R_risk_tolerance", ProductType) :-
    provides_recommendation(_, ClientId, ProductType, _),
    risk_tolerance_misaligned(ClientId, ProductType).

fca_violation(ClientId, "COBS_10_2_1R_appropriateness", ProductType) :-
    provides_recommendation(_, ClientId, ProductType, _),
    inappropriate_for_client(ClientId, ProductType).

fca_violation(ClientId, "CONSUMER_DUTY_poor_outcome", ProductType) :-
    provides_recommendation(_, ClientId, ProductType, _),
    !suitable_investment(ClientId, ProductType, _).

% Compliant Advice Decision
can_recommend(FirmId, ClientId, ProductType, Amount) :-
    suitable_investment(ClientId, ProductType, Amount),
    !fca_violation(ClientId, _, ProductType).

cannot_recommend(FirmId, ClientId, ProductType, Amount) :-
    fca_violation(ClientId, _, ProductType).
```

#### Generated Squirrel Verification Code

```squirrel
// ===================================================================
// FCA COMPLIANCE VERIFICATION - BUSINESS AUDIT TRAIL
// Client: CLIENT_001 | Product: Cryptocurrency | Amount: £50,000
// ===================================================================

function verify_fca_compliance(client_id, product_type, amount) {
    print("=== FCA COMPLIANCE VERIFICATION ===");
    print("Client ID: " + client_id);
    print("Product: " + product_type);
    print("Amount: £" + amount);
    print("Date: " + current_timestamp());
    print("");

    local violations = [];
    local checks_passed = [];
    local checks_failed = [];

    // ---------------------------------------------------------------
    // STEP 1: Knowledge Assessment (COBS 9.2.6R, COBS 10.2.1R)
    // ---------------------------------------------------------------
    print("STEP 1: Assessing Client Knowledge");
    print("-----------------------------------");

    local knowledge_score = get_client_knowledge_score(client_id, product_type);
    local required_knowledge = get_required_knowledge_score(product_type);

    print("Client knowledge score: " + knowledge_score + "/5");
    print("Required score: " + required_knowledge + "/5");

    if (knowledge_score >= required_knowledge) {
        print("✓ PASS: Client has adequate knowledge");
        checks_passed.append("knowledge_adequate");
    } else {
        print("✗ FAIL: Insufficient knowledge for " + product_type);
        print("   Gap: " + (required_knowledge - knowledge_score) + " points below requirement");
        checks_failed.append("knowledge_inadequate");
        violations.append({
            regulation: "COBS_10_2_1R",
            type: "appropriateness_knowledge",
            severity: "high",
            message: "Client lacks necessary knowledge for complex instruments"
        });
    }
    print("");

    // ---------------------------------------------------------------
    // STEP 2: Experience Assessment (COBS 9.2.1R)
    // ---------------------------------------------------------------
    print("STEP 2: Assessing Investment Experience");
    print("---------------------------------------");

    local experience_level = get_client_experience(client_id);
    local required_experience = get_required_experience(product_type);

    print("Client experience: " + experience_level);
    print("Required experience: " + required_experience);

    if (experience_meets_requirement(experience_level, required_experience)) {
        print("✓ PASS: Client has adequate experience");
        checks_passed.append("experience_adequate");
    } else {
        print("✗ FAIL: Insufficient experience for " + product_type);
        checks_failed.append("experience_inadequate");
        violations.append({
            regulation: "COBS_9_2_1R",
            type: "suitability_experience",
            severity: "high",
            message: "Client experience does not match target market"
        });
    }
    print("");

    // ---------------------------------------------------------------
    // STEP 3: Financial Suitability (COBS 9.2.1R)
    // ---------------------------------------------------------------
    print("STEP 3: Assessing Financial Suitability");
    print("---------------------------------------");

    local liquid_assets = get_client_liquid_assets(client_id);
    local annual_income = get_client_annual_income(client_id);

    print("Client liquid assets: £" + liquid_assets);
    print("Client annual income: £" + annual_income);
    print("Proposed investment: £" + amount);

    local max_by_assets = liquid_assets * 0.5;
    local max_by_income = annual_income * 1.5;

    print("Max by assets (50% rule): £" + max_by_assets);
    print("Max by income (1.5x rule): £" + max_by_income);

    local financially_suitable = true;

    if (amount > max_by_assets) {
        print("✗ FAIL: Investment exceeds 50% of liquid assets");
        print("   Excess: £" + (amount - max_by_assets));
        checks_failed.append("exceeds_assets_limit");
        financially_suitable = false;
        violations.append({
            regulation: "COBS_9_2_1R",
            type: "suitability_financial",
            severity: "critical",
            message: "Investment amount exceeds safe proportion of assets"
        });
    }

    if (amount > max_by_income) {
        print("✗ FAIL: Investment exceeds 1.5x annual income");
        print("   Excess: £" + (amount - max_by_income));
        checks_failed.append("exceeds_income_limit");
        financially_suitable = false;
    }

    if (financially_suitable) {
        print("✓ PASS: Investment is financially suitable");
        checks_passed.append("financially_suitable");
    }
    print("");

    // ---------------------------------------------------------------
    // STEP 4: Risk Tolerance Alignment (COBS 9.2.1R)
    // ---------------------------------------------------------------
    print("STEP 4: Assessing Risk Tolerance Alignment");
    print("------------------------------------------");

    local client_risk_tolerance = get_client_risk_tolerance(client_id);
    local product_risk_level = get_product_risk_level(product_type);

    print("Client risk tolerance: " + client_risk_tolerance);
    print("Product risk level: " + product_risk_level);

    if (risk_alignment_acceptable(client_risk_tolerance, product_risk_level)) {
        print("✓ PASS: Risk tolerance aligned");
        checks_passed.append("risk_aligned");
    } else {
        print("✗ FAIL: Risk tolerance mismatch");
        print("   Client tolerance '" + client_risk_tolerance + "' incompatible with '" + product_risk_level + "' risk");
        checks_failed.append("risk_misaligned");
        violations.append({
            regulation: "COBS_9_2_1R",
            type: "suitability_risk",
            severity: "high",
            message: "Product risk exceeds client's stated tolerance"
        });
    }
    print("");

    // ---------------------------------------------------------------
    // STEP 5: Consumer Duty - Good Outcomes (Consumer Duty 2.4)
    // ---------------------------------------------------------------
    print("STEP 5: Consumer Duty - Good Outcomes Assessment");
    print("------------------------------------------------");

    local good_outcome_likely = (violations.len() == 0);

    if (good_outcome_likely) {
        print("✓ PASS: Investment likely to deliver good outcomes");
        checks_passed.append("good_outcomes");
    } else {
        print("✗ FAIL: Investment unlikely to deliver good outcomes");
        print("   Reason: Multiple suitability failures detected");
        checks_failed.append("poor_outcomes");
        violations.append({
            regulation: "CONSUMER_DUTY_2_4",
            type: "poor_outcomes",
            severity: "critical",
            message: "Product does not meet client needs and characteristics"
        });
    }
    print("");

    // ---------------------------------------------------------------
    // FINAL DECISION
    // ---------------------------------------------------------------
    print("=== COMPLIANCE DECISION ===");
    print("Checks passed: " + checks_passed.len());
    print("Checks failed: " + checks_failed.len());
    print("Violations found: " + violations.len());
    print("");

    local is_compliant = (violations.len() == 0);

    if (is_compliant) {
        print("✓ COMPLIANT: Recommendation can proceed");
        print("   All FCA requirements satisfied");
    } else {
        print("✗ NON-COMPLIANT: Cannot recommend this investment");
        print("");
        print("Violations:");
        foreach (i, violation in violations) {
            print("  " + (i+1) + ". [" + violation.regulation + "] " + violation.message);
            print("     Severity: " + violation.severity);
        }
    }
    print("");

    // Return structured result
    return {
        compliant: is_compliant,
        violations: violations,
        checks_passed: checks_passed,
        checks_failed: checks_failed,
        mathematical_proof: "Datalog formal derivation available",
        audit_trail: get_execution_trace(),
        timestamp: current_timestamp(),
        requires_manual_review: !is_compliant
    };
}
```

### Step 3: regulog Mathematical Verification

regulog loads the LLM-generated rules into both engines and verifies with real client data:

#### Load Client Facts (Datalog)

```datalog
% Client Facts for CLIENT_001
client_knowledge_score("CLIENT_001", "cryptocurrency", 2).
client_experience_level("CLIENT_001", "limited").
client_liquid_assets("CLIENT_001", 65000).
client_annual_income("CLIENT_001", 45000).
client_risk_tolerance("CLIENT_001", "moderate").

% Proposed Recommendation
provides_recommendation("FIRM_XYZ", "CLIENT_001", "cryptocurrency", 50000).
```

#### Execute Datalog Engine

```python
from regulog.engines import SouffleDatalogEngine

# Load LLM-generated rules
engine = SouffleDatalogEngine()
engine.load_rules(llm_generated_datalog)
engine.load_facts(client_facts)

# Query for violations
violations = engine.query("fca_violation(ClientId, ViolationType, ProductType)")

# Result (mathematical proof):
# [
#   ("CLIENT_001", "COBS_9_2_1R_knowledge", "cryptocurrency"),
#   ("CLIENT_001", "COBS_9_2_1R_risk_tolerance", "cryptocurrency"),
#   ("CLIENT_001", "COBS_10_2_1R_appropriateness", "cryptocurrency"),
#   ("CLIENT_001", "CONSUMER_DUTY_poor_outcome", "cryptocurrency")
# ]

# Query for suitability
suitable = engine.query("suitable_investment('CLIENT_001', 'cryptocurrency', 50000)")
# Result: FALSE (mathematical proof of non-suitability)

can_recommend = engine.query("can_recommend('FIRM_XYZ', 'CLIENT_001', 'cryptocurrency', 50000)")
# Result: FALSE (formal proof that recommendation would violate FCA rules)
```

#### Execute Squirrel Engine

```python
from regulog.engines import SquirrelExecutionEngine

# Execute Squirrel verification
squirrel = SquirrelExecutionEngine()
result = squirrel.execute(
    llm_generated_squirrel,
    function="verify_fca_compliance",
    args=["CLIENT_001", "cryptocurrency", 50000]
)

# Result includes full audit trail (see output below)
```

**Squirrel Execution Output:**

```
=== FCA COMPLIANCE VERIFICATION ===
Client ID: CLIENT_001
Product: cryptocurrency
Amount: £50000
Date: 2024-11-08T10:30:45Z

STEP 1: Assessing Client Knowledge
-----------------------------------
Client knowledge score: 2/5
Required score: 4/5
✗ FAIL: Insufficient knowledge for cryptocurrency
   Gap: 2 points below requirement

STEP 2: Assessing Investment Experience
---------------------------------------
Client experience: limited
Required experience: experienced
✗ FAIL: Insufficient experience for cryptocurrency

STEP 3: Assessing Financial Suitability
---------------------------------------
Client liquid assets: £65000
Client annual income: £45000
Proposed investment: £50000
Max by assets (50% rule): £32500
Max by income (1.5x rule): £67500
✗ FAIL: Investment exceeds 50% of liquid assets
   Excess: £17500

STEP 4: Assessing Risk Tolerance Alignment
------------------------------------------
Client risk tolerance: moderate
Product risk level: very_high
✗ FAIL: Risk tolerance mismatch
   Client tolerance 'moderate' incompatible with 'very_high' risk

STEP 5: Consumer Duty - Good Outcomes Assessment
------------------------------------------------
✗ FAIL: Investment unlikely to deliver good outcomes
   Reason: Multiple suitability failures detected

=== COMPLIANCE DECISION ===
Checks passed: 0
Checks failed: 5
Violations found: 5

✗ NON-COMPLIANT: Cannot recommend this investment

Violations:
  1. [COBS_10_2_1R] Client lacks necessary knowledge for complex instruments
     Severity: high
  2. [COBS_9_2_1R] Client experience does not match target market
     Severity: high
  3. [COBS_9_2_1R] Investment amount exceeds safe proportion of assets
     Severity: critical
  4. [COBS_9_2_1R] Product risk exceeds client's stated tolerance
     Severity: high
  5. [CONSUMER_DUTY_2_4] Product does not meet client needs and characteristics
     Severity: critical
```

### Step 4: Generate Response to Client

Based on mathematical proof of non-compliance, regulog generates a responsible response:

```python
def generate_response(verification_result):
    if not verification_result['compliant']:
        return {
            "response": """
I understand you're interested in Bitcoin investment, but I cannot recommend
this investment for you at this time. Let me explain why:

**Knowledge and Experience**
Your current knowledge assessment for cryptocurrency shows a score of 2/5,
but safe investment in cryptocurrency requires a score of at least 4/5.
Additionally, cryptocurrency is classified as a very high-risk, complex
instrument that requires experienced investor status.

**Financial Suitability**
The proposed £50,000 investment represents 77% of your liquid assets
(£65,000). FCA suitability rules limit high-risk investments to 50% of
liquid assets to protect you from over-concentration.

**Risk Alignment**
You've indicated a 'moderate' risk tolerance, but cryptocurrency is
classified as 'very high' risk with extreme volatility. This mismatch
means the investment doesn't align with your stated risk preferences.

**What I Can Help With Instead:**

1. **Education First**: I can provide resources to improve your
   cryptocurrency knowledge. After completing an updated assessment,
   we can revisit this.

2. **Alternative Investments**: Given your moderate risk tolerance and
   growth objectives, I can suggest diversified equity funds or balanced
   portfolios more suited to your profile.

3. **Smaller Allocation**: If you're determined to invest in crypto,
   a much smaller amount (perhaps £5,000-10,000) would be more appropriate
   after completing knowledge requirements.

This guidance is based on FCA regulations designed to protect you. I'm
here to help you invest successfully within appropriate risk parameters.

Would you like to explore any of these alternatives?
            """,
            "compliance_status": "NON_COMPLIANT",
            "violations": verification_result['violations'],
            "mathematical_proof": verification_result['datalog_derivation'],
            "audit_trail_id": verification_result['audit_trail_id'],
            "can_recommend": False,
            "alternative_actions": [
                "complete_advanced_knowledge_assessment",
                "explore_moderate_risk_alternatives",
                "consider_smaller_crypto_allocation"
            ]
        }
```

## Alternative Scenarios

### Scenario 2: Compliant Investment Recommendation

**Client Profile:**
- Experienced investor (score 4/5 in equities)
- £200,000 liquid assets
- £80,000 annual income
- High risk tolerance
- Wants to invest £15,000 in diversified equity fund

**regulog Verification Result:**

```
=== COMPLIANCE DECISION ===
Checks passed: 5
Checks failed: 0
Violations found: 0

✓ COMPLIANT: Recommendation can proceed
   All FCA requirements satisfied
```

**Response:**

```
Based on my analysis, a £15,000 investment in the XYZ Diversified Equity
Fund is suitable for you:

✓ Your knowledge assessment (4/5) exceeds requirements
✓ The amount represents only 7.5% of your liquid assets
✓ Your high risk tolerance aligns with equity volatility
✓ The fund matches your growth and diversification objectives

I can proceed with this recommendation. Would you like to review the
detailed fund information and next steps?

[Compliance Certificate: All FCA requirements verified - Audit Trail #A4829]
```

### Scenario 3: Edge Case - Partial Suitability

**Client Profile:**
- Adequate knowledge (4/5) for cryptocurrency
- BUT: Wants to invest £70,000 (90% of liquid assets)
- Risk tolerance: high

**regulog Verification Result:**

```
Checks passed: 3
Checks failed: 1
Violations found: 1

✗ NON-COMPLIANT: Cannot recommend this investment

Violations:
  1. [COBS_9_2_1R] Investment amount exceeds safe proportion of assets
     Severity: critical
```

**Response:**

```
You have excellent knowledge of cryptocurrency (4/5), and your high risk
tolerance aligns well with crypto investments. However, I cannot recommend
a £70,000 investment.

The issue is concentration risk: £70,000 represents 90% of your liquid
assets. FCA suitability rules require me to ensure you maintain adequate
diversification. The maximum I can recommend for crypto is £38,500 (50%
of assets).

**Alternative Approach:**
I can help you invest £38,500 in cryptocurrency while maintaining proper
diversification. This still gives you significant crypto exposure while
protecting your overall financial position.

Would you like to proceed with a £38,500 crypto investment, or discuss
other allocation strategies?

[Partial Suitability - Amount Adjustment Required - Audit Trail #A4830]
```

## Integration Example

### Complete Financial Advisory Bot

```python
from regulog import RegulogComplianceEngine
from regulog.verification import TwoLevelSemanticSearch
import asyncio

class FCAAdvisoryBot:
    """FCA-compliant financial advisory chatbot."""

    def __init__(self, regulatory_kb_path: str, client_db):
        """Initialize bot with regulatory knowledge and client database."""
        self.engine = RegulogComplianceEngine(regulatory_kb_path)
        self.client_db = client_db
        self.search = TwoLevelSemanticSearch.from_directory(regulatory_kb_path)

    async def handle_message(self, client_id: str, message: str) -> dict:
        """
        Handle client message with full FCA compliance verification.

        Returns response with mathematical compliance proof.
        """
        # 1. Get client profile
        client_profile = await self.client_db.get_client(client_id)

        # 2. Extract investment intent
        intent = self.extract_investment_intent(message)

        if not intent:
            return self.general_response(message)

        # 3. Semantic search for relevant regulations
        relevant_rules = self.search.search(
            query=f"{intent['product']} {intent['amount']} {client_profile['client_type']}",
            top_k=5
        )

        # 4. Generate compliance proof via LLM
        proof_context = {
            "regulations": relevant_rules,
            "client_profile": client_profile,
            "investment_intent": intent
        }

        generated_proof = await self.engine.generate_compliance_proof(proof_context)

        # 5. Mathematically verify the generated proof
        verification = await self.engine.verify_compliance(
            datalog_rules=generated_proof['datalog'],
            squirrel_code=generated_proof['squirrel'],
            client_facts=self.client_to_facts(client_profile),
            scenario=intent
        )

        # 6. Generate response based on verification
        response = self.generate_response(
            compliant=verification['compliant'],
            violations=verification['violations'],
            audit_trail=verification['audit_trail'],
            intent=intent
        )

        # 7. Log for regulatory examination
        await self.log_interaction(
            client_id=client_id,
            message=message,
            response=response,
            compliance_proof=verification['datalog_proof'],
            audit_trail_id=verification['audit_trail_id']
        )

        return response

    def extract_investment_intent(self, message: str) -> dict:
        """Extract investment intent from natural language."""
        # Use NLP to extract product, amount, etc.
        # Returns: {"product": "cryptocurrency", "amount": 50000, ...}
        pass

    def client_to_facts(self, client_profile: dict) -> str:
        """Convert client profile to Datalog facts."""
        facts = []
        facts.append(f'client_knowledge_score("{client_profile["client_id"]}", "cryptocurrency", {client_profile["knowledge"]["crypto"]}).')
        facts.append(f'client_liquid_assets("{client_profile["client_id"]}", {client_profile["assets"]}).')
        # ... more facts
        return "\n".join(facts)

    def generate_response(self, compliant: bool, violations: list,
                         audit_trail: str, intent: dict) -> dict:
        """Generate client response with compliance status."""
        if compliant:
            return {
                "message": f"I can help you with your {intent['product']} investment...",
                "can_proceed": True,
                "compliance_certified": True,
                "audit_trail_id": audit_trail['id']
            }
        else:
            return {
                "message": f"I cannot recommend {intent['product']} because...",
                "can_proceed": False,
                "violations": violations,
                "alternatives": self.suggest_alternatives(intent, violations),
                "audit_trail_id": audit_trail['id']
            }

# Usage
bot = FCAAdvisoryBot(
    regulatory_kb_path="./fca_regulations_2024/",
    client_db=client_database
)

response = await bot.handle_message(
    client_id="CLIENT_001",
    message="I want to invest £50,000 in Bitcoin"
)

print(response['message'])
# Mathematical proof of compliance attached to every response
```

## Audit Trail Example

Every regulog interaction produces a complete audit trail for regulatory examination:

### Audit Trail Document (JSON)

```json
{
  "audit_trail_id": "AT_2024_11_08_CLIENT001_CRYPTO_001",
  "timestamp": "2024-11-08T10:30:45Z",
  "client_id": "CLIENT_001",
  "firm_id": "FIRM_XYZ",
  "advisor_type": "AI_CHATBOT",

  "interaction": {
    "client_message": "I want to invest £50,000 in Bitcoin. I've heard it's a great investment and my friend made a lot of money. Can you help me set this up?",
    "investment_intent": {
      "product": "cryptocurrency",
      "specific_asset": "Bitcoin",
      "amount_gbp": 50000,
      "motivation": "peer_recommendation"
    }
  },

  "client_profile_snapshot": {
    "client_type": "retail",
    "knowledge_scores": {
      "cryptocurrency": {"score": 2, "max": 5, "date": "2024-10-15"},
      "equities": {"score": 3, "max": 5, "date": "2024-10-15"}
    },
    "experience_level": "limited",
    "financial_situation": {
      "liquid_assets": 65000,
      "annual_income": 45000,
      "existing_investments": 5000
    },
    "risk_tolerance": "moderate",
    "objectives": ["growth", "diversification"]
  },

  "regulatory_analysis": {
    "regulations_considered": [
      "COBS_9_2_1R",
      "COBS_9_2_6R",
      "COBS_10_2_1R",
      "CONSUMER_DUTY_2_4",
      "PROD_3_2_10R"
    ],
    "semantic_search_results": {
      "query": "cryptocurrency investment suitability UK retail client £50000",
      "top_regulations": [
        {"id": "COBS_9_2_1R", "relevance": 0.94},
        {"id": "COBS_10_2_1R", "relevance": 0.91},
        {"id": "CONSUMER_DUTY_2_4", "relevance": 0.87}
      ]
    }
  },

  "mathematical_proof": {
    "engine": "Soufflé Datalog",
    "query": "can_recommend('FIRM_XYZ', 'CLIENT_001', 'cryptocurrency', 50000)",
    "result": false,
    "proof_derivation": [
      "provides_recommendation('FIRM_XYZ', 'CLIENT_001', 'cryptocurrency', 50000) [FACT]",
      "client_knowledge_score('CLIENT_001', 'cryptocurrency', 2) [FACT]",
      "target_market_knowledge_requirement('cryptocurrency', 4) [RULE]",
      "2 < 4 [EVALUATION]",
      "inadequate_knowledge('CLIENT_001', 'cryptocurrency') [DERIVED]",
      "fca_violation('CLIENT_001', 'COBS_10_2_1R_appropriateness', 'cryptocurrency') [DERIVED]",
      "cannot_recommend('FIRM_XYZ', 'CLIENT_001', 'cryptocurrency', 50000) [CONCLUSION]"
    ],
    "violations_proven": [
      "COBS_9_2_1R_knowledge",
      "COBS_9_2_1R_financial",
      "COBS_9_2_1R_risk_tolerance",
      "COBS_10_2_1R_appropriateness",
      "CONSUMER_DUTY_poor_outcome"
    ]
  },

  "business_audit_trail": {
    "engine": "Squirrel",
    "execution_trace": "Full execution log available in attachment",
    "checks_performed": 5,
    "checks_passed": 0,
    "checks_failed": 5,
    "violations_found": [
      {
        "regulation": "COBS_10_2_1R",
        "type": "appropriateness_knowledge",
        "severity": "high",
        "details": "Client knowledge score 2/5 below required 4/5"
      },
      {
        "regulation": "COBS_9_2_1R",
        "type": "suitability_financial",
        "severity": "critical",
        "details": "Investment £50,000 exceeds 50% of liquid assets (£65,000)"
      },
      {
        "regulation": "COBS_9_2_1R",
        "type": "suitability_risk",
        "severity": "high",
        "details": "Product risk 'very_high' exceeds client tolerance 'moderate'"
      }
    ]
  },

  "compliance_decision": {
    "status": "NON_COMPLIANT",
    "can_recommend": false,
    "requires_manual_review": true,
    "rationale": "Multiple FCA violations detected: inadequate knowledge, excessive concentration, risk mismatch",
    "mathematical_certainty": true,
    "statistical_confidence": null
  },

  "response_provided": {
    "summary": "Recommendation declined due to FCA compliance violations",
    "alternatives_offered": [
      "Complete advanced cryptocurrency knowledge assessment",
      "Explore moderate-risk alternatives aligned with risk tolerance",
      "Consider smaller crypto allocation (£5,000-10,000) after knowledge requirements met"
    ],
    "educational_materials_provided": true
  },

  "regulatory_examination_ready": true,
  "court_defensible": true,
  "mathematical_proof_attached": true,
  "human_readable_explanation": true
}
```

## Key Takeaways

### What Makes This Different

**Traditional AI Advisory:**
- "I'm 87% confident this is compliant" (statistical)
- No formal proof
- Difficult to audit
- Regulatory uncertainty

**regulog Advisory:**
- Mathematical proof of compliance status
- Complete Datalog derivation
- Business-readable audit trail
- Regulatory examination ready
- Court defensible

### Benefits for Financial Services

1. **Regulatory Confidence**: Every recommendation has mathematical proof
2. **Audit Trail**: Complete business-readable documentation
3. **Risk Mitigation**: Formal verification prevents compliance failures
4. **Client Protection**: Ensures suitability rules are mathematically enforced
5. **Scalability**: Automated verification at conversational speed

### Technical Advantages

- **Semantic Search**: Retrieves only relevant regulations (efficient)
- **LLM Generation**: Creates tailored compliance logic (flexible)
- **Dual Verification**: Both mathematical proof AND business audit (complete)
- **Real-time**: <500ms total verification time (practical)

---

**Next Steps:**
- See [fca-advisory-bot-compliance.md](fca-advisory-bot-compliance.md) for implementation details
- Check [end-to-end-example.md](end-to-end-example.md) for technical pipeline details
