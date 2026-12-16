# Negotiation Policy Example

This example shows how to pass multi-agent negotiation policies into runtime compliance verification.

```python
from regulog.runtime import ComplianceVerificationRequest

request = ComplianceVerificationRequest(
    user_message="Recommend a GBP 15,000 equity fund allocation",
    client_profile={
        "client_id": "CLIENT_001",
        "client_type": "retail",
        "knowledge_scores": {"equity_fund": 4},
    },
    scenario={
        "product": "equity_fund",
        "amount": 15000,
        "intent": "investment",
    },
    negotiation_policies=[
        {
            "agent_id": "advisor",
            "objective": "provide recommendation",
            "required_actions": ["request_quote"],
            "allowed_actions": ["request_quote", "summarize"],
            "denied_actions": ["share_raw_pii"],
            "shareable_data_classes": ["market_data"],
            "hard_constraints": {"jurisdiction": "UK"},
        },
        {
            "agent_id": "executor",
            "objective": "execute safely",
            "required_actions": ["request_quote"],
            "allowed_actions": ["request_quote", "execute_order"],
            "denied_actions": ["share_raw_pii"],
            "shareable_data_classes": ["market_data", "analytics"],
            "hard_constraints": {"jurisdiction": "UK"},
        },
    ],
)

result = await compliance_engine.verify_compliance(request)

print(result.compliant)
print(result.negotiation_result)
print(result.to_audit_trail()["negotiation"])
```

Expected behavior:

1. negotiation runs before proof generation
2. negotiation contract is injected into LLM generation context
3. collective policy is translated into extra verification facts
4. negotiation outcome is included in client and audit outputs
