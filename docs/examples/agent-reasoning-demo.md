# Agent Reasoning Demo: Mathematical Verification

*Example of how an LLM agent might use regulog for self-verification*

## Scenario

An agent is asked: "If I have a sequence that doubles each term starting from 2, what's the sum of the first 5 terms?"

Instead of just providing an answer, the agent generates Squirrel code to verify its reasoning.

## Agent-Generated Squirrel Code

```squirrel
// Agent generates this code to verify its mathematical reasoning
class MathematicalReasoning {
    sequence = [];
    reasoning_steps = [];

    function generateSequence(first_term, multiplier, count) {
        this.addReasoningStep("Generating geometric sequence",
                             "first=" + first_term + ", multiplier=" + multiplier + ", count=" + count);

        sequence.clear();
        local current = first_term;

        for(local i = 0; i < count; i++) {
            sequence.append(current);
            current *= multiplier;
        }

        this.addReasoningStep("Generated sequence", sequence.tostring());
        return sequence;
    }

    function calculateSum(seq) {
        this.addReasoningStep("Calculating sum of sequence", "");

        local sum = 0;
        foreach(term in seq) {
            sum += term;
        }

        this.addReasoningStep("Sum calculated", "sum=" + sum);
        return sum;
    }

    function verifyGeometricSum(first_term, multiplier, count) {
        // Use geometric series formula: S_n = a(r^n - 1)/(r - 1)
        this.addReasoningStep("Verifying with geometric series formula", "");

        local formula_sum;
        if(multiplier == 1) {
            formula_sum = first_term * count;
        } else {
            local r_to_n = pow(multiplier, count);
            formula_sum = first_term * (r_to_n - 1) / (multiplier - 1);
        }

        this.addReasoningStep("Formula result", "formula_sum=" + formula_sum);
        return formula_sum;
    }

    function addReasoningStep(description, details) {
        reasoning_steps.append({
            step: reasoning_steps.len() + 1,
            description: description,
            details: details,
            timestamp: clock()
        });
    }

    function executeReasoning() {
        try {
            // Generate the sequence: 2, 4, 8, 16, 32
            local seq = this.generateSequence(2, 2, 5);

            // Calculate sum by iteration
            local iterative_sum = this.calculateSum(seq);

            // Verify using geometric series formula
            local formula_sum = this.verifyGeometricSum(2, 2, 5);

            // Cross-verify results
            local tolerance = 0.001;
            local results_match = abs(iterative_sum - formula_sum) < tolerance;

            assert(results_match, "Iterative and formula results don't match!");

            return {
                success: true,
                sequence: seq,
                iterative_sum: iterative_sum,
                formula_sum: formula_sum,
                verified: results_match,
                reasoning_trace: reasoning_steps,
                confidence: 0.95
            };

        } catch(error) {
            return {
                success: false,
                error: error,
                reasoning_trace: reasoning_steps,
                confidence: 0.0
            };
        }
    }
}

// Agent executes the reasoning
local reasoner = MathematicalReasoning();
local result = reasoner.executeReasoning();

// Display results for verification
print("=== AGENT REASONING VERIFICATION ===");
print("Success: " + result.success);
print("Sequence: " + result.sequence.tostring());
print("Iterative Sum: " + result.iterative_sum);
print("Formula Sum: " + result.formula_sum);
print("Verified: " + result.verified);
print("Confidence: " + result.confidence);

print("\n=== REASONING TRACE ===");
foreach(step in result.reasoning_trace) {
    print("Step " + step.step + ": " + step.description);
    if(step.details != "") {
        print("  Details: " + step.details);
    }
}
```

## Expected Output

```
=== AGENT REASONING VERIFICATION ===
Success: true
Sequence: [2, 4, 8, 16, 32]
Iterative Sum: 62
Formula Sum: 62
Verified: true
Confidence: 0.95

=== REASONING TRACE ===
Step 1: Generating geometric sequence
  Details: first=2, multiplier=2, count=5
Step 2: Generated sequence
  Details: [2, 4, 8, 16, 32]
Step 3: Calculating sum of sequence
Step 4: Sum calculated
  Details: sum=62
Step 5: Verifying with geometric series formula
Step 6: Formula result
  Details: formula_sum=62
```

## Agent Verification Benefits

### 1. **Logical Consistency**
The agent verifies its answer using two different methods (iterative vs. formula), catching potential errors.

### 2. **Execution Trace**
Every reasoning step is captured and can be inspected, making the agent's logic transparent.

### 3. **Error Detection**
If the agent made a mistake in either calculation method, the assertion would fail and indicate the error.

### 4. **Confidence Scoring**
Based on successful verification, the agent can provide a confidence score for its answer.

## Advanced Verification Example

```squirrel
// More sophisticated verification with edge case testing
class AdvancedMathVerification extends MathematicalReasoning {
    function runComprehensiveTests() {
        local test_cases = [
            {first: 1, mult: 2, count: 3, expected: 7},    // 1+2+4 = 7
            {first: 3, mult: 3, count: 4, expected: 120},  // 3+9+27+81 = 120
            {first: 5, mult: 1, count: 4, expected: 20},   // 5+5+5+5 = 20
            {first: 2, mult: 2, count: 5, expected: 62}    // Original problem
        ];

        local all_passed = true;
        local test_results = [];

        foreach(test in test_cases) {
            local seq = this.generateSequence(test.first, test.mult, test.count);
            local calculated_sum = this.calculateSum(seq);
            local formula_sum = this.verifyGeometricSum(test.first, test.mult, test.count);

            local test_passed = (calculated_sum == test.expected) &&
                              (abs(formula_sum - test.expected) < 0.001);

            test_results.append({
                test: test,
                calculated: calculated_sum,
                formula: formula_sum,
                passed: test_passed
            });

            if(!test_passed) all_passed = false;
        }

        return {
            all_tests_passed: all_passed,
            individual_results: test_results,
            confidence: all_passed ? 0.98 : 0.3
        };
    }
}

// Agent runs comprehensive verification
local advanced_reasoner = AdvancedMathVerification();
local test_results = advanced_reasoner.runComprehensiveTests();

print("Comprehensive Test Results: " + test_results.all_tests_passed);
print("Final Confidence: " + test_results.confidence);
```

## C API Integration Example

How the regulog engine would execute this:

```c
// C code that would run the agent's Squirrel reasoning
RegulogAgentContext* ctx = regulog_create_agent_context(1024*1024, 5000); // 1MB, 5s limit

const char* agent_reasoning_code = "/* ... the Squirrel code above ... */";

RegulogExecutionResult result = regulog_execute_reasoning(ctx, agent_reasoning_code);

if(result.success) {
    printf("Agent reasoning verified successfully\n");
    printf("Execution time: %ldms\n", result.execution_time);
    printf("Memory used: %zu bytes\n", result.memory_used);

    // Extract agent's answer and confidence
    // ... parse result from Squirrel execution ...
} else {
    printf("Agent reasoning failed: %s\n", result.error);
}

regulog_destroy_agent_context(ctx);
```

## Key Insights

1. **Executable Proofs**: The agent doesn't just claim the answer is 62; it provides executable proof with multiple verification methods.

2. **Transparent Reasoning**: Every step is logged and traceable, making the agent's logic inspectable.

3. **Self-Correction**: If the agent made an error in logic, the cross-verification would catch it automatically.

4. **Confidence Calibration**: Based on verification success, the agent can provide calibrated confidence scores.

5. **Reusable Components**: The verification logic becomes a reusable component for similar mathematical problems.

This demonstrates how regulog enables agents to move from "trust me" answers to "here's my proof" reasoning with executable verification.