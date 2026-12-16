# First Verification

This guide walks you through a complete compliance verification scenario.

---

## Scenario: Investment Suitability

You need to verify whether a retail client can invest in cryptocurrency under FCA regulations.

**Client Profile:**

| Attribute | Value |
|-----------|-------|
| Client ID | CLIENT_001 |
| Type | Retail |
| Knowledge Score (Crypto) | 2/5 |
| Risk Tolerance | Moderate |
| Liquid Assets | 65,000 |

**Proposed Investment:**

| Attribute | Value |
|-----------|-------|
| Product | Cryptocurrency (Bitcoin) |
| Amount | 50,000 |

---

## Step 1: Set Up the Engine

```python
import asyncio
from regulog import RegulogEngine, RegulogConfig

# Configure the engine
config = RegulogConfig(
    max_verification_time_ms=10,  # 10ms max for real-time
    min_overall_quality=0.75,
)

engine = RegulogEngine(config)
```

---

## Step 2: Load Rule Set

```python
async def setup():
    await engine.initialize()
    await engine.load_rule_set("./rules/fca_suitability.srf")
```

---

## Step 3: Prepare Entity Data

```python
entity_data = {
    "client_id": "CLIENT_001",
    "client_type": "retail",
    "knowledge_scores": {
        "cryptocurrency": 2,
        "equity_fund": 3,
        "bonds": 4,
    },
    "risk_tolerance": "moderate",
    "liquid_assets": 65000,
    "proposed_investment": {
        "product": "cryptocurrency",
        "amount": 50000,
    }
}
```

---

## Step 4: Run Verification

```python
async def verify():
    result = await engine.verify_compliance(
        entity_data=entity_data,
        rule_set_path="./rules/fca_suitability.srf",
        verification_context={
            "regulation_version": "2024.1",
            "jurisdiction": "UK",
        }
    )
    return result

result = asyncio.run(verify())
```

---

## Step 5: Interpret Results

### Compliance Status

```python
print(f"Verification ID: {result.verification_id}")
print(f"Compliant: {result.compliance_status}")
print(f"Time: {result.verification_time_ms}ms")
```

Output:
```
Verification ID: REGULOG_20251110_115047_82eb28ff
Compliant: False
Time: 5ms
```

### Violations

```python
if result.violations:
    print("Violations:")
    for v in result.violations:
        print(f"  Rule: {v['rule_id']}")
        print(f"  Reason: {v['reason']}")
        print(f"  Regulation: {v['regulation_ref']}")
```

Output:
```
Violations:
  Rule: COBS_10_2_1R
  Reason: Client knowledge score (2) below required threshold (4)
  Regulation: FCA COBS 10.2.1R - Assessing suitability
```

### Mathematical Proof (Datalog)

```python
proof = result.formal_analysis
print("Derivation Steps:")
for step in proof.get('derivation_steps', []):
    print(f"  {step['step_number']}: {step['predicate']}")
    print(f"     Bindings: {step['bindings']}")
```

Output:
```
Derivation Steps:
  1: inadequate_knowledge("CLIENT_001", "cryptocurrency")
     Bindings: score=2, threshold=4
  2: fca_violation("CLIENT_001", "COBS_10_2_1R")
     Bindings: regulation="FCA COBS 10.2"
  3: can_recommend("CLIENT_001", "cryptocurrency", 50000)
     Bindings: result=False
```

### Business Audit Trail (Squirrel)

```python
audit = result.business_audit
print("Audit Trail:")
print(audit.get('formatted_output', ''))
```

Output:
```
=== FCA COMPLIANCE VERIFICATION ===
Client: CLIENT_001 (Retail)
Product: Cryptocurrency
Amount: 50,000

STEP 1: Knowledge Assessment
  - Client knowledge score: 2/5
  - Required threshold: 4/5
  - Status: FAIL

STEP 2: Investment Amount Assessment
  - Proposed: 50,000 (77% of liquid assets)
  - Recommended maximum: 20% of liquid assets
  - Status: FAIL

DECISION: NON-COMPLIANT
Reason: Multiple suitability requirements not met
Regulation Reference: FCA COBS 10.2.1R
```

---

## Complete Example

```python
import asyncio
from regulog import RegulogEngine, RegulogConfig

async def full_verification():
    # Setup
    config = RegulogConfig(max_verification_time_ms=10)
    engine = RegulogEngine(config)
    await engine.initialize()

    # Entity data
    entity = {
        "client_id": "CLIENT_001",
        "client_type": "retail",
        "knowledge_scores": {"cryptocurrency": 2},
        "liquid_assets": 65000,
        "proposed_investment": {
            "product": "cryptocurrency",
            "amount": 50000,
        }
    }

    # Verify
    result = await engine.verify_compliance(
        entity_data=entity,
        rule_set_path="./rules/fca_suitability.srf"
    )

    # Report
    print(f"Compliant: {result.compliance_status}")
    print(f"Time: {result.verification_time_ms}ms")

    if not result.compliance_status:
        print("\nViolations found:")
        for v in result.violations:
            print(f"  - {v['rule_id']}: {v['reason']}")

        print("\nSuggested actions:")
        print("  1. Improve client knowledge through education")
        print("  2. Consider alternative products matching client experience")
        print("  3. Reduce investment amount to suitable level")

    return result

if __name__ == "__main__":
    asyncio.run(full_verification())
```

---

## Understanding the Dual-Engine Output

regulog uses two engines that must agree:

| Engine | Purpose | Output |
|--------|---------|--------|
| **Souffle (Datalog)** | Mathematical proof | Formal derivation tree |
| **Squirrel** | Business audit | Human-readable trace |

Both engines independently evaluate the same rules. If they disagree, the system flags an inconsistency for review.

---

## Next Steps

- [Core Concepts](../user-guide/core-concepts.md) - Understand the architecture
- [Compliance Verification](../user-guide/compliance-verification.md) - Advanced verification
- [FCA Compliance Bot](../examples/fca-compliance-bot.md) - Complete example
