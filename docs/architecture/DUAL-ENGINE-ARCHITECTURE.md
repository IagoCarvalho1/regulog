# regulog Dual-Engine Architecture: Always Both

*Why regulog always uses Soufflé + Squirrel together for complete compliance verification*

## Architectural Principle

**regulog always uses both engines for every verification. This is not configurable - it's the fundamental regulog value proposition.**

## Why Both Engines Are Essential

### **The Enterprise Reality**

Even "simple" compliance scenarios become complex in enterprise environments:

**Question**: "Is DTI > 40%?"
**Enterprise Needs**:
- ✅ **Mathematical proof** that DTI calculation is correct
- ✅ **Audit trail** showing who checked, when, and how
- ✅ **Debugging capability** when calculations fail
- ✅ **Regulatory documentation** for examination readiness
- ✅ **Integration** with existing compliance systems

**Soufflé alone**: Provides mathematical proof
**Squirrel adds**: All the operational requirements enterprises actually need

### **Different Audiences, Different Needs**

| **Audience** | **Needs** | **Engine** |
|--------------|-----------|------------|
| **Legal Team** | Mathematical proof for court defense | Soufflé formal derivations |
| **Compliance Team** | Step-by-step audit trails | Squirrel execution traces |
| **Technical Team** | Debugging and troubleshooting | Squirrel interactive debugging |
| **Regulators** | Both mathematical certainty AND clear explanation | Both engines |
| **Auditors** | Complete verification documentation | Combined output |

### **Regulatory Examination Requirements**

**FCA Examiner**: "Prove this decision was compliant"

**regulog Response**:
- **Soufflé**: `fca_violation("CLIENT-001", "risk_mismatch") :- [formal mathematical proof]`
- **Squirrel**: "Step 1: Assessed client knowledge... Step 2: Identified risk mismatch... Step 3: Generated required warning..."

**You need BOTH for complete regulatory defense.**

## Standard regulog Verification Process

### **Every regulog Verification Follows This Pattern**:

```
1. Input: Compliance context and business rules
   ↓
2. Soufflé Analysis: Formal mathematical rule derivation
   ↓
3. Translation Layer: Convert Datalog results to Squirrel code
   ↓
4. Squirrel Execution: Generate business audit trails
   ↓
5. Combined Output: Mathematical proof + business documentation
```

### **Example: Credit Decision Verification**

#### **Step 1: Input Data**
```json
{
  "client_id": "CLIENT-001",
  "investment_proposal": {"asset_class": "crypto", "amount": 50000},
  "client_knowledge": {"crypto": "novice"},
  "client_profile": {"risk_tolerance": "low"}
}
```

#### **Step 2: Soufflé Formal Analysis**
```datalog
// Formal rule derivation
client_knowledge("CLIENT-001", "crypto", "novice").
investment_proposal("CLIENT-001", "crypto", 50000, 1.0).
product_risk("crypto", "very_high").

// Derived violations
fca_violation("CLIENT-001", "risk_experience_mismatch") :-
    client_knowledge("CLIENT-001", "crypto", "novice"),
    investment_proposal("CLIENT-001", "crypto", _, _),
    product_risk("crypto", "very_high").

// Compliance determination
compliant_advice("CLIENT-001") :- !fca_violation("CLIENT-001", _).
```

#### **Step 3: Translation Layer**
```cpp
// Automatic translation from Datalog to Squirrel
std::string generateSquirrelFromDatalog(SouffleResults results) {
    std::ostringstream code;

    code << "function verify_fca_compliance(client_id) {\n";
    code << "    print(\"=== FCA Compliance Check: \" + client_id + \" ===\");\n";

    // Generate code based on Datalog violations
    for (auto& violation : results.violations) {
        code << "    print(\"⚠️ VIOLATION: " << violation.type << "\");\n";
        code << "    print(\"   Reason: " << violation.details << "\");\n";
    }

    code << "    return {formal_proof: \"Datalog derivation\", audit_ready: true};\n";
    code << "}\n";

    return code.str();
}
```

#### **Step 4: Squirrel Business Execution**
```squirrel
// Generated business verification code
function verify_fca_compliance(client_id) {
    print("=== FCA Compliance Check: " + client_id + " ===");
    print("Timestamp: " + get_current_timestamp());
    print("Regulatory Framework: FCA COBS 9.2");

    // Check knowledge assessment (derived from Datalog)
    print("\nStep 1: Checking client knowledge assessment...");
    local knowledge_check = verify_knowledge_assessment(client_id);
    print("   Result: " + knowledge_check.status);

    // Check risk/experience alignment (derived from Datalog)
    print("\nStep 2: Checking risk/experience alignment...");
    local risk_mismatch = check_risk_experience_mismatch(client_id);
    if (risk_mismatch.detected) {
        print("   ⚠️ VIOLATION DETECTED: " + risk_mismatch.type);
        print("   Details: " + risk_mismatch.description);
        print("   Required Action: Provide FCA suitability warning");

        local warning_check = verify_warning_provided(client_id);
        print("   Warning Status: " + warning_check.status);
    }

    print("\n=== Verification Complete ===");

    return {
        client_id: client_id,
        formal_proof: "Mathematical Datalog derivation available",
        violations_detected: risk_mismatch.detected,
        business_audit_trail: get_execution_trace(),
        regulatory_examination_ready: true,
        timestamp: get_current_timestamp()
    };
}
```

#### **Step 5: Combined Output**
```json
{
  "verification_id": "VER-20241227-001",
  "client_id": "CLIENT-001",
  "verification_timestamp": "2024-12-27T10:30:00Z",

  "formal_analysis": {
    "engine": "Soufflé Datalog",
    "rules_evaluated": 15,
    "facts_derived": 8,
    "violations_detected": 1,
    "mathematical_proof": "fca_violation(CLIENT-001, risk_experience_mismatch) :- client_knowledge(CLIENT-001, crypto, novice), investment_proposal(CLIENT-001, crypto, 50000, 1.0), product_risk(crypto, very_high).",
    "formal_certainty": 1.0
  },

  "business_execution": {
    "engine": "Squirrel",
    "execution_time_ms": 5,
    "audit_trail": [
      "Step 1: Knowledge assessment verified - NOVICE level",
      "Step 2: Risk alignment check - MISMATCH detected",
      "Step 3: FCA warning requirement - CONFIRMED",
      "Step 4: Compliance status - WARNING REQUIRED"
    ],
    "interactive_debugging_available": true
  },

  "regulatory_package": {
    "fca_compliant": false,
    "violations": ["risk_experience_mismatch"],
    "required_actions": ["provide_suitability_warning"],
    "mathematical_certainty": true,
    "business_documentation": "complete",
    "examination_ready": true
  }
}
```

## Implementation Architecture

### **Core regulog Engine**
```cpp
class RegulogDualEngine {
private:
    SouffleEngine formal_engine;          // Mathematical analysis
    SquirrelEngine business_engine;       // Business execution
    TranslationLayer translator;          // Datalog → Squirrel
    OutputCombiner combiner;              // Unified results

public:
    RegulogVerificationResult verify(ComplianceContext context) {
        // Step 1: Formal analysis
        auto formal_results = formal_engine.analyzeCompliance(context);

        // Step 2: Generate business verification
        auto squirrel_code = translator.generateSquirrelCode(formal_results);

        // Step 3: Execute business verification
        auto business_results = business_engine.execute(squirrel_code, context);

        // Step 4: Combine outputs
        return combiner.createRegulatoryPackage(formal_results, business_results);
    }
};
```

### **No Configuration Options**
- **Always use both engines**
- **Always provide both outputs**
- **Always deliver complete regulatory package**
