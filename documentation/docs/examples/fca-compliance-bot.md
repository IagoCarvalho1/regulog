# FCA Compliance Bot

A complete example of building an FCA-compliant financial advisory bot.

---

## Overview

This example demonstrates building a conversational bot that provides FCA-compliant financial advice using regulog's dual-engine verification.

**Features:**
- Natural language understanding
- Real-time compliance verification
- Mathematical proofs + audit trails
- Helpful responses with alternatives

---

## Architecture

```mermaid
graph TB
    A[User Query] --> B[Intent Extraction]
    B --> C[Compliance Engine]
    C --> D[Souffle Engine]
    C --> E[Squirrel Engine]
    D --> F{Both Agree?}
    E --> F
    F -->|Yes| G[Response Generator]
    F -->|No| H[Manual Review]
    G --> I[User Response]
```

---

## Setup

```python
from regulog.bot import FCAAdvisoryBot
from regulog_runtime import ComplianceEngine

# Define client profiles
client_profiles = {
    "CLIENT_001": {
        "name": "John Smith",
        "experience": "limited",
        "risk_tolerance": "moderate",
        "liquid_assets": 65000,
        "knowledge_scores": {
            "cryptocurrency": 2,
            "equity_fund": 3,
            "bonds": 4
        }
    },
    "CLIENT_002": {
        "name": "Sarah Johnson",
        "experience": "experienced",
        "risk_tolerance": "moderate-high",
        "liquid_assets": 150000,
        "knowledge_scores": {
            "cryptocurrency": 4,
            "equity_fund": 4,
            "bonds": 5
        }
    }
}

# Create compliance engine
engine = ComplianceEngine()
await engine.initialize()

# Create bot
bot = FCAAdvisoryBot(
    compliance_engine=engine,
    client_profiles=client_profiles
)
```

---

## Basic Usage

```python
# Chat with the bot
response = await bot.chat(
    message="I want to invest 50,000 in Bitcoin",
    client_id="CLIENT_001"
)

print(response.message)
print(f"Compliant: {response.compliant}")
print(f"Verification ID: {response.verification_id}")
```

**Example Output:**
```
I cannot recommend this investment because:

1. Your knowledge score (2/5) is below the required level (4/5) for
   cryptocurrency investments [FCA COBS 10.2.1R]

2. The proposed investment (77% of your liquid assets) exceeds the
   recommended concentration limit (20%) for high-risk products

Alternatives you might consider:
- Complete our cryptocurrency education module to improve your knowledge
- Consider a smaller position (up to 13,000) to stay within guidelines
- Look at regulated crypto funds with additional investor protections
- Explore lower-risk products matching your current experience level

Verification ID: REGULOG_20251110_115047_82eb28ff
```

---

## Intent Extraction

The bot extracts investment intent from natural language:

```python
# All of these are recognized:
"I want to invest 50,000 in Bitcoin"
"Can I put 50k into cryptocurrency?"
"I'd like to buy 50000 worth of BTC"
"Invest 50 thousand in crypto"

# Extracted intent:
{
    "product": "cryptocurrency",
    "amount": 50000,
    "action": "invest"
}
```

---

## Compliance Verification

Each request triggers dual-engine verification:

```python
# Access verification details
result = response.verification_result

# Mathematical proof
print("Datalog Derivation:")
for step in result.formal_analysis['derivation_steps']:
    print(f"  {step['step_number']}: {step['predicate']}")

# Business audit trail
print("\nAudit Trail:")
print(result.business_audit['formatted_output'])
```

**Datalog Output:**
```
Step 1: client_knowledge("CLIENT_001", "cryptocurrency", 2)
Step 2: knowledge_threshold("cryptocurrency", 4)
Step 3: inadequate_knowledge("CLIENT_001", "cryptocurrency")
  Evaluation: 2 < 4 [TRUE]
Step 4: fca_violation("CLIENT_001", "COBS_10_2_1R")
Step 5: can_recommend("CLIENT_001", "cryptocurrency", 50000)
  Result: FALSE
```

**Squirrel Output:**
```
=== FCA COMPLIANCE VERIFICATION ===
Client: CLIENT_001 (John Smith)
Product: Cryptocurrency
Amount: 50,000

STEP 1: Knowledge Assessment
  Client knowledge score: 2/5
  Required threshold: 4/5
  Status: FAIL

STEP 2: Amount Assessment
  Proposed: 50,000 (77% of assets)
  Recommended max: 20%
  Status: FAIL

DECISION: NON-COMPLIANT
Violations: 2
```

---

## Conversation Context

The bot maintains conversation history:

```python
# First message
r1 = await bot.chat("I want to invest in Bitcoin", "CLIENT_001")
# "I cannot recommend this investment..."

# Follow-up
r2 = await bot.chat("Why not?", "CLIENT_001")
# Detailed explanation with regulations

# Another follow-up
r3 = await bot.chat("What are my alternatives?", "CLIENT_001")
# Specific alternatives based on profile
```

---

## Switching Clients

```python
# Check as different client
response = await bot.chat(
    message="I want to invest 15,000 in an equity fund",
    client_id="CLIENT_002"  # More experienced client
)

# Result: COMPLIANT
# Sarah has the knowledge and capacity for this investment
```

---

## Complete Bot Implementation

```python
from dataclasses import dataclass
from typing import Dict, Any, List, Optional

@dataclass
class BotResponse:
    message: str
    compliant: bool
    verification_id: str
    verification_result: Optional[Any] = None
    suggestions: List[str] = None

class FCAAdvisoryBot:
    def __init__(
        self,
        compliance_engine,
        client_profiles: Dict[str, Dict]
    ):
        self.engine = compliance_engine
        self.profiles = client_profiles
        self.conversations: Dict[str, List[Dict]] = {}

    async def chat(
        self,
        message: str,
        client_id: str
    ) -> BotResponse:
        # Get client profile
        profile = self.profiles.get(client_id)
        if not profile:
            return BotResponse(
                message="Unknown client",
                compliant=False,
                verification_id=""
            )

        # Extract intent
        intent = self._extract_intent(message)

        # Verify compliance
        result = await self.engine.verify(
            client_profile=profile,
            product=intent['product'],
            amount=intent['amount']
        )

        # Generate response
        if result.compliant:
            response_msg = self._generate_compliant_response(
                intent, profile, result
            )
        else:
            response_msg = self._generate_non_compliant_response(
                intent, profile, result
            )

        # Track conversation
        self._add_to_history(client_id, message, response_msg)

        return BotResponse(
            message=response_msg,
            compliant=result.compliant,
            verification_id=result.verification_id,
            verification_result=result
        )

    def _extract_intent(self, message: str) -> Dict[str, Any]:
        # Extract product and amount from message
        # (Uses LLM or regex patterns)
        ...

    def _generate_compliant_response(
        self,
        intent: Dict,
        profile: Dict,
        result: Any
    ) -> str:
        return f"""
Based on my assessment, I can proceed with your request to invest
{intent['amount']:,} in {intent['product']}.

This investment is suitable because:
- Your knowledge score ({profile['knowledge_scores'].get(intent['product'], 'N/A')}/5)
  meets the requirements
- The amount is within appropriate limits for your risk profile

Would you like me to proceed with this investment?

Verification ID: {result.verification_id}
"""

    def _generate_non_compliant_response(
        self,
        intent: Dict,
        profile: Dict,
        result: Any
    ) -> str:
        reasons = self._format_violations(result.violations)
        suggestions = self._generate_alternatives(intent, profile)

        return f"""
I cannot recommend this investment because:

{reasons}

Alternatives you might consider:
{suggestions}

Verification ID: {result.verification_id}
"""
```

---

## CLI Interface

Run the bot interactively:

```bash
python examples/fca_bot_cli.py
```

**Commands:**
```
/help      - Show help
/profile   - Show current client profile
/history   - Show conversation history
/clear     - Clear conversation
/switch CLIENT_ID - Switch client
/quit      - Exit
```

---

## Testing

```bash
# Run bot tests
python -m pytest tests/unit/test_fca_advisory_bot.py -v

# Run compliance engine tests
python -m pytest tests/integration/test_compliance_engine.py -v
```

---

## Next Steps

- [Multi-Document Processing](multi-document-processing.md) - Process multiple regulations
- [Compliance Verification](../user-guide/compliance-verification.md) - Verification details
- [RegulogEngine API](../components/regulog-engine.md) - Full API reference
