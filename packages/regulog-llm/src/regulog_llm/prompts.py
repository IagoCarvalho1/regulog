"""Compliance proof generation prompts.

Prompt templates and builders for LLM-based compliance proof generation.
Optimized for generating Datalog rules and Squirrel verification code that
satisfy regulog's dual-engine consistency requirement.
"""

from __future__ import annotations

from typing import Any, Dict, List

from regulog_runtime.proof_generator import ProofGenerationContext


class CompliancePromptBuilder:
    """Build optimized prompts for compliance proof generation.

    Constructs prompts that guide LLMs to generate:

    1. Datalog rules for mathematical verification
    2. Squirrel code for business audit trails
    3. Both together in a structured format
    """

    def __init__(self, include_examples: bool = True):
        """Initialize prompt builder.

        Args:
            include_examples: Include example rules in prompts (default: True)
        """
        self.include_examples = include_examples

    def build_combined_prompt(self, context: ProofGenerationContext) -> str:
        """Build prompt for generating both Datalog and Squirrel code.

        This is the main prompt used for dual-engine proof generation.

        Args:
            context: Complete generation context

        Returns:
            Formatted prompt string
        """
        sections = []

        # 1. System context
        sections.append(self._build_system_context())

        # 2. Regulations
        sections.append(self._build_regulations_section(context.regulations))

        # 3. Client scenario
        sections.append(self._build_scenario_section(context.scenario, context.client_profile))

        # 4. Task description
        sections.append(self._build_task_section())

        # 5. Examples (if enabled)
        if self.include_examples:
            sections.append(self._build_examples_section())

        # 6. Output format requirements
        sections.append(self._build_output_format_section())

        return "\n\n".join(sections)

    def _build_system_context(self) -> str:
        """Build system context explaining regulog's dual-engine approach."""
        return """# regulog Compliance Verification Code Generation

You are an expert at generating formal compliance verification code for regulog's dual-engine architecture.

regulog uses TWO verification engines that must agree:
1. **Soufflé Datalog Engine**: Provides mathematical proofs of compliance/non-compliance
2. **Squirrel Audit Engine**: Provides human-readable audit trails for regulatory examination

Your task is to generate BOTH:
- Datalog rules for mathematical verification
- Squirrel code for business audit trails

CRITICAL: Both implementations must reach the SAME compliance decision (compliant or non-compliant).
If Datalog proves non-compliance, Squirrel must also identify violations and vice versa."""

    def _build_regulations_section(self, regulations: List[Dict[str, Any]]) -> str:
        """Build section describing relevant regulations."""
        lines = ["# Relevant Regulations"]
        lines.append("")
        lines.append("The following regulations apply to this scenario:")
        lines.append("")

        for i, reg in enumerate(regulations, 1):
            reg_id = reg.get("id", f"REG_{i}")
            reg_text = reg.get("text", "").strip()
            relevance = reg.get("relevance", 0.0)

            lines.append(f"## {i}. {reg_id} (Relevance: {relevance:.2f})")
            lines.append(f"{reg_text}")
            lines.append("")

        return "\n".join(lines)

    def _build_scenario_section(
        self,
        scenario: Dict[str, Any],
        client_profile: Dict[str, Any],
    ) -> str:
        """Build section describing the client scenario."""
        lines = ["# Client Scenario"]
        lines.append("")

        # Investment intent
        product = scenario.get("product", "unknown")
        amount = scenario.get("amount", 0)

        lines.append("## Investment Proposal")
        lines.append(f"- Product: {product}")
        lines.append(f"- Amount: £{amount:,}")
        lines.append("")

        # Client profile
        client_id = client_profile.get("client_id", "UNKNOWN")
        client_type = client_profile.get("client_type", "retail")

        lines.append("## Client Profile")
        lines.append(f"- Client ID: {client_id}")
        lines.append(f"- Client Type: {client_type}")

        # Knowledge scores
        if "knowledge_scores" in client_profile:
            lines.append("")
            lines.append("### Knowledge Assessments")
            for product_type, score in client_profile["knowledge_scores"].items():
                if isinstance(score, dict):
                    score_val = score.get("score", "N/A")
                    max_score = score.get("max_score", 5)
                    lines.append(f"- {product_type}: {score_val}/{max_score}")
                else:
                    lines.append(f"- {product_type}: {score}/5")

        # Financial situation
        if "financial_situation" in client_profile:
            financial = client_profile["financial_situation"]
            lines.append("")
            lines.append("### Financial Situation")
            if "liquid_assets" in financial:
                lines.append(f"- Liquid Assets: £{financial['liquid_assets']:,}")
            if "annual_income" in financial:
                lines.append(f"- Annual Income: £{financial['annual_income']:,}")

        # Risk tolerance
        if "risk_tolerance" in client_profile:
            lines.append("")
            lines.append(f"### Risk Tolerance: {client_profile['risk_tolerance']}")

        # Experience
        if "investment_experience" in client_profile:
            lines.append(f"### Experience Level: {client_profile['investment_experience']}")

        lines.append("")
        return "\n".join(lines)

    def _build_task_section(self) -> str:
        """Build section describing the generation task."""
        return """# Task

Generate compliance verification code using regulog's dual-engine architecture.

## Requirements

1. **Datalog Rules** (for Soufflé engine):
   - Define predicates for each compliance check
   - Create rules for detecting violations
   - Include a main query predicate (e.g., `can_recommend`)
   - Use clear, descriptive predicate names
   - Follow Datalog syntax (rules end with `.`, use `:-` for implications)

2. **Squirrel Code** (for audit trail):
   - Create a main verification function
   - Print clear step-by-step audit trail
   - Perform the same compliance checks as Datalog
   - Mark checks with PASS or FAIL
   - Return structured result with violations list
   - Include detailed explanations for regulators

3. **Consistency**:
   - Both must reach the SAME compliance decision
   - If Datalog finds violations, Squirrel must too
   - Violation types must match between engines"""

    def _build_examples_section(self) -> str:
        """Build section with example code."""
        return """# Example Format

## Example Datalog Rules

```datalog
% Product risk classifications
product_risk_level("cryptocurrency", "very_high").
product_complexity("cryptocurrency", "complex").

% Knowledge requirements
target_market_knowledge("cryptocurrency", 4).

% Knowledge assessment
adequate_knowledge(Client, Product) :-
    client_knowledge_score(Client, Product, Score),
    target_market_knowledge(Product, Required),
    Score >= Required.

inadequate_knowledge(Client, Product) :-
    client_knowledge_score(Client, Product, Score),
    target_market_knowledge(Product, Required),
    Score < Required.

% Violation detection
fca_violation(Client, "COBS_10_2_1R_knowledge", Product) :-
    inadequate_knowledge(Client, Product),
    recommendation(_, Client, Product, _).

% Main compliance query
can_recommend(Firm, Client, Product, Amount) :-
    recommendation(Firm, Client, Product, Amount),
    !fca_violation(Client, _, Product).
```

## Example Squirrel Code

```squirrel
function verify_compliance(client_id, product, amount) {
    print("=== FCA COMPLIANCE VERIFICATION ===");
    print("Client: " + client_id);
    print("Product: " + product);
    print("");

    local violations = [];
    local checks_passed = [];
    local checks_failed = [];

    // STEP 1: Knowledge Assessment
    print("STEP 1: Assessing Client Knowledge");
    print("-----------------------------------");

    local knowledge_score = 2;  // From client profile
    local required_score = 4;

    print("Client knowledge score: " + knowledge_score + "/5");
    print("Required score: " + required_score + "/5");

    if (knowledge_score >= required_score) {
        print("PASS: Adequate knowledge");
        checks_passed.append("knowledge_adequate");
    } else {
        print("FAIL: Insufficient knowledge");
        checks_failed.append("knowledge_adequate");
        violations.append({
            regulation: "COBS_10_2_1R",
            type: "appropriateness_knowledge",
            severity: "high",
            message: "Client lacks necessary knowledge for complex instruments"
        });
    }

    print("");
    print("=== COMPLIANCE DECISION ===");
    print("Violations found: " + violations.len());

    local compliant = (violations.len() == 0);

    if (compliant) {
        print("COMPLIANT: Recommendation can proceed");
    } else {
        print("NON-COMPLIANT: Cannot recommend");
    }

    return {
        compliant: compliant,
        violations: violations,
        checks_passed: checks_passed,
        checks_failed: checks_failed
    };
}
```"""

    def _build_output_format_section(self) -> str:
        """Build section specifying output format."""
        return """# Output Format

Please provide your response in the following format:

## DATALOG RULES

```datalog
[Your complete Datalog program here]
```

**Entry Query**: `[The main query predicate, e.g., can_recommend("FIRM", "CLIENT", "product", amount)]`

**Violation Predicates**: `[List violation predicate names, e.g., fca_violation]`

## SQUIRREL CODE

```squirrel
[Your complete Squirrel verification function here]
```

**Entry Function**: `[Function name to call, e.g., verify_compliance]`

**Arguments**: `[List expected arguments, e.g., client_id, product, amount]`

## IMPORTANT NOTES

1. Ensure BOTH Datalog and Squirrel reach the SAME compliance decision
2. Use actual values from the client profile and scenario
3. Include ALL relevant regulatory checks from the provided regulations
4. Make the Squirrel output very clear and readable for regulatory examination
5. In Datalog, violations should be detectable via the violation predicates
6. In Squirrel, violations should be in the returned violations array

Generate the code now, following this exact format."""

    def build_datalog_only_prompt(self, context: ProofGenerationContext) -> str:
        """Build prompt for generating only Datalog rules."""
        return f"""Generate Datalog rules for FCA compliance verification.

Regulations:
{self._build_regulations_section(context.regulations)}

Scenario:
{self._build_scenario_section(context.scenario, context.client_profile)}

Generate complete Datalog rules with violation detection."""

    def build_squirrel_only_prompt(self, context: ProofGenerationContext) -> str:
        """Build prompt for generating only Squirrel code."""
        return f"""Generate Squirrel compliance verification code with audit trail.

Regulations:
{self._build_regulations_section(context.regulations)}

Scenario:
{self._build_scenario_section(context.scenario, context.client_profile)}

Generate Squirrel function that prints clear audit trail and returns violations."""


__all__ = ["CompliancePromptBuilder"]
