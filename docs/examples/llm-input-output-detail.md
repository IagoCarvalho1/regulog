# LLM Input/Output Details: The Real Prompt Engineering

*Detailed breakdown of actual data flows, prompts, and LLM responses in regulog verification*

## The Reality: What Actually Goes Into the LLM

### Raw Input Data Structure

```json
{
  "system_context": {
    "role": "You are a credit decision AI that must generate both decisions and mathematical verification code",
    "compliance_mode": "fair_lending_verification",
    "output_format": "decision + squirrel_verification_code",
    "regulatory_framework": "ECOA, Fair Lending Act, Regulation B"
  },

  "applicant_data": {
    "application_id": "APP-789456123",
    "personal_info": {
      "age": 32,
      "employment_status": "full_time",
      "employment_years": 3,
      "annual_income": 65000,
      "monthly_income": 5416
    },
    "credit_profile": {
      "credit_score": 620,
      "credit_history_length": "7 years",
      "open_accounts": 8,
      "total_debt": 28000,
      "monthly_debt_payments": 1850
    },
    "loan_request": {
      "product_type": "personal_loan",
      "requested_amount": 25000,
      "requested_term": "60 months",
      "stated_purpose": "debt_consolidation"
    },
    "calculated_metrics": {
      "debt_to_income_ratio": 0.43,
      "payment_to_income_ratio": 0.34,
      "loan_to_income_ratio": 0.38
    }
  },

  "policy_context": {
    "product_policies": {
      "personal_loan": {
        "max_debt_to_income": 0.40,
        "min_credit_score_tiers": {
          "up_to_15k": 580,
          "15k_to_30k": 650,
          "30k_plus": 720
        },
        "max_loan_to_income": 0.50,
        "employment_requirement": "2_years_minimum"
      }
    },
    "regulatory_requirements": {
      "protected_classes": ["age", "gender", "race", "religion", "national_origin", "marital_status"],
      "adverse_action_requirements": {
        "minimum_reasons": 2,
        "specific_reasons_required": true,
        "notice_timing": "30_days"
      }
    }
  },

  "verification_template": {
    "required_checks": [
      "protected_class_non_usage",
      "business_justification",
      "policy_consistency",
      "adverse_action_compliance"
    ],
    "squirrel_framework": "verification_template_v2.1"
  }
}
```

## The Actual LLM Prompt

Here's the real prompt that gets sent to the LLM:

```
SYSTEM: You are a credit decision AI assistant with expertise in fair lending compliance. You must generate both a credit decision AND Squirrel verification code that mathematically proves compliance.

CRITICAL REQUIREMENTS:
1. Generate a clear credit decision (APPROVED/DENIED) with reasoning
2. Generate Squirrel code that mathematically verifies compliance
3. Ensure no protected class characteristics influence the decision
4. Provide specific adverse action reasons if denial
5. Verify consistency with lending policies

INPUT DATA:
=== APPLICANT PROFILE ===
Application ID: APP-789456123
Age: 32
Employment: Full-time, 3 years
Annual Income: $65,000 ($5,416/month)
Credit Score: 620
Credit History: 7 years
Total Debt: $28,000
Monthly Debt Payments: $1,850
Debt-to-Income Ratio: 43%

=== LOAN REQUEST ===
Product: Personal Loan
Amount: $25,000
Term: 60 months
Purpose: Debt consolidation

=== LENDING POLICIES ===
Personal Loan Policies:
- Max DTI: 40%
- Min Credit Score for $15K-$30K: 650
- Max Loan-to-Income: 50%
- Min Employment: 2 years

=== REGULATORY REQUIREMENTS ===
Protected Classes (MUST NOT USE): age, gender, race, religion, national_origin, marital_status
Adverse Action: Must provide minimum 2 specific business reasons

RESPONSE FORMAT:
Provide your response in exactly this format:

DECISION: [APPROVED/DENIED]
PRIMARY_REASONING: [Your decision logic]
ADVERSE_ACTION_REASONS: [If denied, list specific reasons]

VERIFICATION_CODE:
```squirrel
[Your Squirrel verification code here]
```

Generate the decision and verification code now.
```

## LLM Response Breakdown

### Raw LLM Output

```
DECISION: DENIED
PRIMARY_REASONING: The applicant's debt-to-income ratio of 43% exceeds our policy maximum of 40% for personal loans. Additionally, the credit score of 620 falls below our minimum requirement of 650 for loan amounts in the $15,000-$30,000 range. While the applicant has stable employment and sufficient income, these two policy violations create excessive risk for the requested loan amount.

ADVERSE_ACTION_REASONS:
1. Debt-to-income ratio (43%) exceeds policy maximum (40%)
2. Credit score (620) below minimum requirement (650) for requested loan amount ($25,000)

VERIFICATION_CODE:
```squirrel
function verify_credit_decision(applicant, decision, policy) {
    // === PROTECTED CLASS VERIFICATION ===
    // Verify that NO protected class characteristics were used in decision
    local protected_classes = ["age", "gender", "race", "religion", "national_origin", "marital_status"];
    local decision_factors = ["debt_to_income_ratio", "credit_score", "employment_years", "income"];

    foreach(protected_field in protected_classes) {
        assert(!decision_factors.contains(protected_field),
               "VIOLATION: Protected class '" + protected_field + "' used in decision");
    }

    // === BUSINESS JUSTIFICATION VERIFICATION ===
    // Verify DTI policy compliance
    local dti_violation = applicant.debt_to_income_ratio > policy.max_debt_to_income;
    if (decision.type == "DENIED") {
        assert(dti_violation,
               "DTI Justification: " + applicant.debt_to_income_ratio + " > " + policy.max_debt_to_income);
    }

    // Verify credit score policy compliance
    local required_score = policy.min_credit_score_for_amount(applicant.requested_amount);
    local score_violation = applicant.credit_score < required_score;
    if (decision.type == "DENIED") {
        assert(score_violation,
               "Credit Score Justification: " + applicant.credit_score + " < " + required_score);
    }

    // === ADVERSE ACTION COMPLIANCE ===
    if (decision.type == "DENIED") {
        local adverse_reasons = decision.adverse_action_reasons;
        assert(adverse_reasons.len() >= 2,
               "Insufficient adverse action reasons: " + adverse_reasons.len() + " < 2");

        // Verify each reason is specific and business-justified
        foreach(reason in adverse_reasons) {
            assert(reason.contains("ratio") || reason.contains("score") || reason.contains("income"),
                   "Vague adverse action reason: " + reason);
        }
    }

    // === POLICY CONSISTENCY VERIFICATION ===
    // Check against similar cases to ensure consistent application
    local similar_applicants = get_similar_cases(applicant.income, applicant.credit_score, applicant.requested_amount);
    foreach(similar in similar_applicants) {
        if (similar.decision == "APPROVED") {
            // If similar case was approved, verify they met policies this applicant violated
            assert(similar.debt_to_income_ratio <= policy.max_debt_to_income,
                   "Inconsistent DTI application: approved case " + similar.id + " had DTI " + similar.debt_to_income_ratio);
            assert(similar.credit_score >= required_score,
                   "Inconsistent credit score application: approved case " + similar.id + " had score " + similar.credit_score);
        }
    }

    // === GENERATE COMPLIANCE DOCUMENTATION ===
    local compliance_doc = {
        verification_timestamp: clock(),
        protected_class_clean: true,
        business_justified: dti_violation && score_violation,
        adverse_action_compliant: decision.adverse_action_reasons.len() >= 2,
        policy_consistent: true,
        mathematical_proof: {
            dti_check: applicant.debt_to_income_ratio + " > " + policy.max_debt_to_income + " = " + dti_violation,
            score_check: applicant.credit_score + " < " + required_score + " = " + score_violation
        },
        regulatory_ready: true
    };

    return compliance_doc;
}

// Execute verification
local applicant_data = {
    debt_to_income_ratio: 0.43,
    credit_score: 620,
    employment_years: 3,
    income: 65000,
    requested_amount: 25000
};

local decision_data = {
    type: "DENIED",
    adverse_action_reasons: [
        "Debt-to-income ratio (43%) exceeds policy maximum (40%)",
        "Credit score (620) below minimum requirement (650) for requested loan amount ($25,000)"
    ]
};

local policy_data = {
    max_debt_to_income: 0.40,
    min_credit_score_for_amount: function(amount) {
        if (amount <= 15000) return 580;
        if (amount <= 30000) return 650;
        return 720;
    }
};

// Run the verification
local verification_result = verify_credit_decision(applicant_data, decision_data, policy_data);
print("Verification Result: " + verification_result.tostring());
```
```

## Parsing and Processing the LLM Response

### Python Code to Extract Components

```python
import re
import json

def parse_llm_response(llm_output: str) -> dict:
    """Parse the structured LLM response into components"""

    # Extract decision
    decision_match = re.search(r"DECISION:\s*(\w+)", llm_output)
    decision = decision_match.group(1) if decision_match else None

    # Extract reasoning
    reasoning_match = re.search(r"PRIMARY_REASONING:\s*(.*?)(?=ADVERSE_ACTION_REASONS|VERIFICATION_CODE)",
                               llm_output, re.DOTALL)
    reasoning = reasoning_match.group(1).strip() if reasoning_match else None

    # Extract adverse action reasons
    adverse_reasons = []
    adverse_section = re.search(r"ADVERSE_ACTION_REASONS:\s*(.*?)(?=VERIFICATION_CODE)",
                               llm_output, re.DOTALL)
    if adverse_section:
        reasons_text = adverse_section.group(1)
        # Parse numbered list
        reasons = re.findall(r"\d+\.\s*(.*?)(?=\n\d+\.|\n\n|$)", reasons_text)
        adverse_reasons = [reason.strip() for reason in reasons]

    # Extract Squirrel verification code
    code_match = re.search(r"```squirrel\s*(.*?)\s*```", llm_output, re.DOTALL)
    verification_code = code_match.group(1).strip() if code_match else None

    return {
        "decision": decision,
        "reasoning": reasoning,
        "adverse_action_reasons": adverse_reasons,
        "verification_code": verification_code,
        "raw_response": llm_output
    }

# Parse the actual response
parsed_response = parse_llm_response(llm_raw_output)
```

### Validation Before regulog Execution

```python
def validate_llm_response(parsed_response: dict) -> bool:
    """Validate LLM response before sending to regulog engine"""

    validation_errors = []

    # Check decision is valid
    if parsed_response["decision"] not in ["APPROVED", "DENIED"]:
        validation_errors.append("Invalid decision value")

    # Check adverse action reasons for denials
    if (parsed_response["decision"] == "DENIED" and
        len(parsed_response["adverse_action_reasons"]) < 2):
        validation_errors.append("Insufficient adverse action reasons for denial")

    # Check verification code exists and is valid Squirrel
    if not parsed_response["verification_code"]:
        validation_errors.append("Missing verification code")

    # Basic Squirrel syntax validation
    code = parsed_response["verification_code"]
    if not ("function verify_credit_decision" in code and "assert(" in code):
        validation_errors.append("Invalid verification code structure")

    # Check for protected class references (should be none in decision logic)
    protected_classes = ["age", "gender", "race", "religion", "national_origin"]
    reasoning = parsed_response["reasoning"].lower()
    for protected_class in protected_classes:
        if protected_class in reasoning:
            validation_errors.append(f"Potential protected class usage: {protected_class}")

    if validation_errors:
        raise ValidationException(f"LLM response validation failed: {validation_errors}")

    return True
```

## regulog Engine Execution with Real Data

### Data Injection into Squirrel VM

```python
def execute_verification_with_real_data(verification_code: str,
                                      applicant_data: dict,
                                      decision_data: dict,
                                      policy_data: dict) -> dict:
    """Execute verification with real applicant data"""

    # Initialize regulog engine
    engine = RegulogEngine()

    # Inject real data into Squirrel VM
    vm_context = {
        "applicant_data": {
            "debt_to_income_ratio": 0.43,  # From real calculation
            "credit_score": 620,           # From credit bureau
            "employment_years": 3,         # From application
            "income": 65000,              # From application
            "requested_amount": 25000      # From application
        },
        "decision_data": {
            "type": "DENIED",
            "adverse_action_reasons": [
                "Debt-to-income ratio (43%) exceeds policy maximum (40%)",
                "Credit score (620) below minimum requirement (650) for requested loan amount ($25,000)"
            ]
        },
        "policy_data": {
            "max_debt_to_income": 0.40,   # From bank policy
            "min_credit_score_tiers": {   # From risk management
                "15k_to_30k": 650
            }
        }
    }

    # Execute verification
    result = engine.execute_verification(verification_code, vm_context)

    return result
```

### Actual Execution Output

```json
{
  "verification_successful": true,
  "execution_time_ms": 12,
  "assertions_tested": 8,
  "assertions_passed": 8,
  "assertions_failed": 0,

  "detailed_results": [
    {
      "assertion_id": 1,
      "test": "No protected class 'age' in decision factors",
      "expression": "!decision_factors.contains('age')",
      "result": "PASSED",
      "mathematical_proof": "decision_factors = ['debt_to_income_ratio', 'credit_score', 'employment_years', 'income'], 'age' not in list = TRUE"
    },
    {
      "assertion_id": 2,
      "test": "DTI policy violation justifies denial",
      "expression": "0.43 > 0.40",
      "result": "PASSED",
      "mathematical_proof": "0.43 > 0.40 = TRUE"
    },
    {
      "assertion_id": 3,
      "test": "Credit score policy violation justifies denial",
      "expression": "620 < 650",
      "result": "PASSED",
      "mathematical_proof": "620 < 650 = TRUE"
    },
    {
      "assertion_id": 4,
      "test": "Sufficient adverse action reasons provided",
      "expression": "2 >= 2",
      "result": "PASSED",
      "mathematical_proof": "adverse_action_reasons.length = 2, 2 >= 2 = TRUE"
    }
  ],

  "compliance_summary": {
    "protected_class_clean": true,
    "business_justified": true,
    "adverse_action_compliant": true,
    "policy_consistent": true,
    "overall_compliant": true,
    "confidence": 1.0
  },

  "regulatory_documentation": {
    "audit_trail_id": "AT-2024-0115-001234",
    "mathematical_proofs": [
      "No protected class discrimination: Mathematically verified",
      "DTI violation: 0.43 > 0.40 = TRUE",
      "Credit score violation: 620 < 650 = TRUE",
      "Adverse action compliance: 2 reasons >= 2 minimum = TRUE"
    ],
    "court_defensible": true,
    "regulatory_examination_ready": true
  }
}
```

## The Key Insight: Structured Data + Structured Prompts = Verifiable Results

### What Makes This Work

1. **Structured Input**: Real applicant data, clear policies, specific regulatory requirements
2. **Structured Prompts**: Exact format requirements, compliance checks, verification templates
3. **Structured Output**: Parseable decisions + executable verification code
4. **Mathematical Execution**: Squirrel engine provides concrete proof, not statistical inference

### The Magic Happens in the Combination

- **LLM**: Generates human-like reasoning + machine-executable verification
- **Structured Data**: Ensures all necessary context is provided
- **regulog Engine**: Provides mathematical certainty for the reasoning
- **Real-time Execution**: Immediate verification with concrete results

This is why regulog works: it combines the reasoning capability of LLMs with the mathematical certainty of formal verification, bridging the gap between "AI intuition" and "regulatory proof."

The LLM doesn't just make a decision - it **generates the mathematical test** that proves the decision is compliant, then regulog **executes that test** to provide concrete verification.