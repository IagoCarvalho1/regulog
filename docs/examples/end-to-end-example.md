# End-to-End regulog Example: Credit Decision Verification

*Complete walkthrough from business problem to verifiable AI solution*

## Business Scenario

**Company**: MegaBank Inc.
**Problem**: AI credit decision system must comply with fair lending laws for regulatory examination
**Stakes**: $15M average fine for fair lending violations, potential $50M+ class action lawsuits
**Current Pain**: Statistical XAI explanations insufficient for regulatory defense

**Regulatory Requirement**:
> "Financial institutions must provide clear, defensible explanations for adverse credit actions that demonstrate compliance with fair lending laws." - Federal Fair Lending Guidelines

## Current vs. regulog Approach

### Current Approach (Insufficient)
```python
# Traditional AI credit system
def make_credit_decision(applicant_data):
    # Black box ML model
    decision = credit_model.predict(applicant_data)

    # Statistical explanation (inadequate)
    explanation = shap_explainer.explain(decision)
    # Output: "Income was 73% important, Credit Score was 68% important"

    return {
        'decision': 'denied' if decision < 0.5 else 'approved',
        'explanation': explanation  # Regulatory examiner: "What does 73% mean?"
    }
```

**Regulatory Examination Failure**:
- Examiner: "Can you prove this decision wasn't discriminatory?"
- Bank: "Our model says income was 73% important..."
- Examiner: "That's not mathematical proof. Here's your $15M fine."

### regulog Approach (Verifiable)
```python
# regulog-enhanced credit system
def make_verifiable_credit_decision(applicant_data):
    # Step 1: AI generates decision + verification code
    ai_response = llm.chat(f"""
    Applicant: {applicant_data}

    Make a credit decision and generate Squirrel verification code that proves:
    1. No protected class discrimination
    2. Business-justified reasons for adverse action
    3. Consistent application of credit criteria

    Return: DECISION + VERIFICATION_CODE
    """)

    decision = extract_decision(ai_response)
    verification_code = extract_verification_code(ai_response)

    # Step 2: Execute mathematical verification
    proof = regulog_engine.verify(verification_code)

    if proof.compliant:
        return {
            'decision': decision,
            'mathematically_verified': True,
            'regulatory_proof': proof.execution_trace,
            'audit_documentation': proof.compliance_docs
        }
    else:
        # Automatic correction or human escalation
        return handle_verification_failure(proof.violations)
```

## Implementation Details

### Step 1: LLM Generates Decision + Verification Code

**Input to LLM**:
```json
{
  "applicant_data": {
    "income": 65000,
    "credit_score": 620,
    "debt_to_income": 0.43,
    "employment_years": 3,
    "age": 32,
    "gender": "female",
    "race": "hispanic"
  },
  "credit_product": "personal_loan",
  "requested_amount": 25000
}
```

**LLM Response**:
```
DECISION: DENIED
REASON: High debt-to-income ratio (43%) exceeds policy threshold (40%) for personal loans. Credit score (620) below preferred range (650+) for requested amount.

VERIFICATION_CODE:
function verify_credit_decision(applicant, decision, policy) {
    // Verify no protected class discrimination
    local protected_fields = ["age", "gender", "race", "religion", "national_origin"];
    foreach(field in protected_fields) {
        assert(!decision_factors.contains(field),
               "Illegal use of protected class: " + field);
    }

    // Verify business justification for denial
    assert(applicant.debt_to_income > policy.max_debt_to_income,
           "DTI verification: " + applicant.debt_to_income + " > " + policy.max_debt_to_income);

    assert(applicant.credit_score < policy.min_credit_score_for_amount(decision.requested_amount),
           "Credit score verification: " + applicant.credit_score + " < required minimum");

    // Verify consistent policy application
    local similar_applicants = get_similar_approved_cases(applicant);
    foreach(similar in similar_applicants) {
        assert(similar.debt_to_income <= policy.max_debt_to_income,
               "Inconsistent application detected with case: " + similar.id);
    }

    // Generate adverse action reasons
    local adverse_reasons = [];
    if (applicant.debt_to_income > policy.max_debt_to_income) {
        adverse_reasons.append("Debt-to-income ratio exceeds policy limit");
    }
    if (applicant.credit_score < policy.min_credit_score_for_amount(decision.requested_amount)) {
        adverse_reasons.append("Credit score below minimum for requested amount");
    }

    assert(adverse_reasons.len() >= 2, "Insufficient adverse action reasons provided");

    return {
        legally_compliant: true,
        business_justified: true,
        adverse_action_reasons: adverse_reasons,
        audit_trail: generate_compliance_documentation(),
        mathematical_proof: "verified"
    };
}
```

### Step 2: regulog Engine Executes Verification

**C Engine Execution**:
```c
// regulog C engine processing
RegulogExecutionResult execute_verification(const char* verification_code) {
    // 1. Parse and compile Squirrel code
    HSQUIRRELVM vm = sq_open(1024);
    sq_compilebuffer(vm, verification_code, strlen(verification_code), "verification", SQTrue);

    // 2. Set up monitoring and compliance checking
    sq_setdebughook(vm, compliance_debug_hook);
    sq_enabledebuginfo(vm, SQTrue);

    // 3. Load applicant data and policy into VM
    load_verification_context(vm, applicant_data, policy_data);

    // 4. Execute verification with full tracing
    sq_pushroottable(vm);
    SQInteger result = sq_call(vm, 1, SQTrue, SQTrue);

    // 5. Extract and validate results
    RegulogExecutionResult execution_result = extract_execution_results(vm);

    // 6. Generate compliance documentation
    execution_result.compliance_docs = generate_regulatory_documentation(vm);

    sq_close(vm);
    return execution_result;
}
```

**Verification Execution Trace**:
```json
{
  "execution_trace": [
    {
      "step": 1,
      "function": "verify_credit_decision",
      "action": "checking_protected_class_usage",
      "assertion": "!decision_factors.contains('gender')",
      "result": "PASSED",
      "timestamp": "2024-01-15T10:30:01.123Z"
    },
    {
      "step": 2,
      "function": "verify_credit_decision",
      "action": "checking_protected_class_usage",
      "assertion": "!decision_factors.contains('race')",
      "result": "PASSED",
      "timestamp": "2024-01-15T10:30:01.124Z"
    },
    {
      "step": 3,
      "function": "verify_credit_decision",
      "action": "verifying_business_justification",
      "assertion": "applicant.debt_to_income (0.43) > policy.max_debt_to_income (0.40)",
      "result": "PASSED",
      "details": "DTI verification: 0.43 > 0.40",
      "timestamp": "2024-01-15T10:30:01.125Z"
    },
    {
      "step": 4,
      "function": "verify_credit_decision",
      "action": "verifying_credit_score_threshold",
      "assertion": "applicant.credit_score (620) < policy.min_credit_score_for_amount(25000) (650)",
      "result": "PASSED",
      "details": "Credit score verification: 620 < 650",
      "timestamp": "2024-01-15T10:30:01.126Z"
    },
    {
      "step": 5,
      "function": "verify_credit_decision",
      "action": "checking_policy_consistency",
      "assertion": "all similar_approved_cases have DTI <= 0.40",
      "result": "PASSED",
      "details": "Reviewed 47 similar cases, all compliant",
      "timestamp": "2024-01-15T10:30:01.130Z"
    },
    {
      "step": 6,
      "function": "verify_credit_decision",
      "action": "generating_adverse_action_reasons",
      "assertion": "adverse_reasons.len() (2) >= 2",
      "result": "PASSED",
      "details": "Generated 2 valid adverse action reasons",
      "timestamp": "2024-01-15T10:30:01.131Z"
    }
  ],
  "final_result": {
    "legally_compliant": true,
    "business_justified": true,
    "all_assertions_passed": true,
    "execution_time_ms": 8,
    "confidence": 1.0
  }
}
```

### Step 3: Generate Regulatory Documentation

**Automated Compliance Report**:
```json
{
  "fair_lending_compliance_report": {
    "report_id": "FL-2024-0115-001234",
    "timestamp": "2024-01-15T10:30:01.131Z",
    "applicant_id": "APP-789456123",
    "decision": "DENIED",

    "mathematical_verification": {
      "verification_engine": "regulog v2.1",
      "execution_successful": true,
      "all_compliance_checks_passed": true,
      "verification_confidence": 1.0
    },

    "protected_class_analysis": {
      "protected_characteristics_considered": false,
      "verification_method": "assertion_based_checking",
      "assertion_results": [
        "PASSED: No age discrimination",
        "PASSED: No gender discrimination",
        "PASSED: No racial discrimination",
        "PASSED: No religious discrimination"
      ]
    },

    "business_justification": {
      "primary_denial_reasons": [
        {
          "reason": "Debt-to-income ratio exceeds policy limit",
          "applicant_value": 0.43,
          "policy_threshold": 0.40,
          "mathematical_verification": "0.43 > 0.40 = TRUE"
        },
        {
          "reason": "Credit score below minimum for requested amount",
          "applicant_value": 620,
          "policy_threshold": 650,
          "mathematical_verification": "620 < 650 = TRUE"
        }
      ],
      "adverse_action_notice_compliant": true
    },

    "consistency_analysis": {
      "similar_cases_reviewed": 47,
      "policy_application_consistent": true,
      "inconsistencies_found": 0,
      "verification_method": "comparative_case_analysis"
    },

    "regulatory_compliance": {
      "fair_lending_act_compliant": true,
      "equal_credit_opportunity_act_compliant": true,
      "adverse_action_notice_generated": true,
      "documentation_complete": true
    },

    "audit_trail": {
      "decision_traceable": true,
      "mathematical_proof_available": true,
      "human_reviewable": true,
      "court_defensible": true
    }
  }
}
```

## Output Comparison: Before vs. After regulog

### Before regulog (Regulatory Failure)

**System Output**:
```json
{
  "decision": "denied",
  "confidence": 0.87,
  "explanation": {
    "income_importance": 0.73,
    "credit_score_importance": 0.68,
    "dti_importance": 0.45
  },
  "reason": "Model determined high risk"
}
```

**Regulatory Examination**:
- **Examiner**: "Can you prove this decision wasn't discriminatory?"
- **Bank**: "Our model shows income was 73% important..."
- **Examiner**: "What does 73% mean mathematically? Can you prove consistency?"
- **Bank**: "Well, it's based on statistical correlations..."
- **Result**: **$15M fine for insufficient fair lending controls**

### After regulog (Regulatory Success)

**System Output**:
```json
{
  "decision": "denied",
  "verification_status": "MATHEMATICALLY_VERIFIED",
  "compliance_confidence": 1.0,

  "mathematical_proof": {
    "protected_class_discrimination": "MATHEMATICALLY_DISPROVEN",
    "business_justification": "MATHEMATICALLY_PROVEN",
    "policy_consistency": "MATHEMATICALLY_VERIFIED",
    "adverse_action_compliance": "MATHEMATICALLY_CONFIRMED"
  },

  "adverse_action_reasons": [
    "Debt-to-income ratio (43%) exceeds policy maximum (40%)",
    "Credit score (620) below minimum (650) for requested loan amount ($25,000)"
  ],

  "regulatory_documentation": "FL-2024-0115-001234.pdf",
  "audit_trail": "complete_execution_trace.json",
  "court_defensible": true
}
```

**Regulatory Examination**:
- **Examiner**: "Can you prove this decision wasn't discriminatory?"
- **Bank**: "Yes. Here's the mathematical proof showing zero protected class usage."
- **Examiner**: "Can you prove business justification?"
- **Bank**: "Yes. DTI 43% > 40% policy limit. Credit score 620 < 650 requirement. Mathematically verified."
- **Examiner**: "Can you prove consistent application?"
- **Bank**: "Yes. We verified 47 similar cases, all had DTI ≤ 40%. Mathematical consistency proven."

## What this example does not show

This walkthrough is illustrative. It was written as a design sketch, not run against a lender's
data, and regulog has no production deployments. In particular:

- No performance, accuracy or throughput figures have been measured for this scenario.
- A proof shows that a decision follows from the encoded rules and the supplied facts. It does
  not show that the rules capture fair-lending law correctly, and no rule set here has been
  reviewed by a regulator or a compliance professional.
- The dialogue with an examiner above is hypothetical.

See the [README status section](../../README.md#status) for what regulog does today.
