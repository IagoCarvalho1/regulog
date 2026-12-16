# Core Concepts

Understanding regulog's architecture and design principles.

---

## Dual-Engine Architecture

regulog's core innovation is combining two verification engines:

```mermaid
graph TB
    subgraph "Dual-Engine Verification"
        Input[Entity Data] --> Souffle[Souffle Engine]
        Input --> Squirrel[Squirrel Engine]
        Souffle --> |Mathematical Proof| Compare{Compare}
        Squirrel --> |Audit Trail| Compare
        Compare --> |Both Agree| Result[Compliance Decision]
    end
```

### Souffle Datalog Engine

- **Purpose**: Mathematical proofs and formal logical derivations
- **Output**: Derivation trees showing exactly how conclusions are reached
- **What it gives you**: a derivation you can inspect. It is correct *relative to the encoded rules and facts*; it says nothing about whether those rules faithfully capture the regulation.

```datalog
// Example Datalog rule
can_recommend(ClientId, ProductId) :-
    client_knowledge(ClientId, ProductId, Score),
    Score >= 4,
    risk_appropriate(ClientId, ProductId).
```

### Squirrel Execution Engine

- **Purpose**: Business-readable audit trails for enterprise use
- **Output**: Human-readable step-by-step verification traces
- **What it gives you**: a step-by-step trace a non-specialist reviewer can follow

```
=== COMPLIANCE VERIFICATION ===
Step 1: Check client knowledge score
  Result: 4/5 (PASS - meets threshold)
Step 2: Check risk appropriateness
  Result: Moderate tolerance, moderate product (PASS)
Final: COMPLIANT
```

### Why Two Engines?

| Need | Souffle Provides | Squirrel Provides |
|------|------------------|-------------------|
| Regulatory defense | Mathematical proof | Business explanation |
| Speed | Sub-millisecond | Audit trail |
| Audit evidence | Formal derivation | Plain English |
| Developer debugging | Logic trace | Step-by-step output |

---

## Squirrel Verification Objects

regulog agents produce **Squirrel Verification Objects** - structured containers that enable compositional verification.

### Object Structure: S = <D, M, V>

Every Squirrel object has three components:

| Component | Symbol | Description |
|-----------|--------|-------------|
| Data | **D** | Primary data payload (extracted rules, aggregated results) |
| Methods | **M** | Queryable methods for programmatic access |
| Verification | **V_Ψ** | Verification context with correctness predicates |

### Example: RuleExtractionObject

```python
from regulog_pipeline.objects import RuleExtractionObject

# Object contains data, methods, and verification context
obj = RuleExtractionObject(
    rules=[...],          # D: Data payload
    metadata={...},       # Part of V_Ψ
    agent_name="PDFProcessorAgent"
)

# M: Query methods
high_conf = obj.query(lambda r: r.confidence > 0.8)
mandatory = obj.get_rules_by_type("mandatory")

# V_Ψ: Verification context
state = obj.get_verification_state()
is_valid = state['verification_context']['is_valid']
```

### Compositional Verification Pattern

Downstream agents query upstream objects programmatically:

```python
def process(self, upstream_object: SquirrelVerificationObject):
    # 1. Check upstream validation
    if not upstream_object.validate():
        raise ValidationError("Upstream object failed validation")

    # 2. Query upstream state
    state = upstream_object.get_verification_state()

    # 3. Filter data using query methods
    high_quality = upstream_object.query(lambda item: item.confidence > 0.8)

    # 4. Produce new Squirrel object
    return NewSquirrelObject(
        data=processed_data,
        metadata={'upstream_summary': state},
        upstream_object=upstream_object
    )
```

---

## Agent Pipeline

regulog processes documents through a multi-agent pipeline:

```mermaid
graph LR
    A[PDF Documents] --> B[PDFProcessorAgent]
    B --> C[RuleExtractionObject]
    C --> D[RuleAggregatorAgent]
    D --> E[AggregatedRulesObject]
    E --> F[ConflictResolverAgent]
    F --> G[ResolvedRulesObject]
    G --> H[LogicSynthesizerAgent]
    H --> I[DatalogRulesObject]
```

### Pipeline Stages

| Stage | Agent | Input | Output |
|-------|-------|-------|--------|
| 1 | PDFProcessorAgent | PDF file | RuleExtractionObject |
| 2 | RuleAggregatorAgent | Multiple RuleExtractionObjects | AggregatedRulesObject |
| 3 | ConflictResolverAgent | AggregatedRulesObject | ResolvedRulesObject |
| 4 | LogicSynthesizerAgent | ResolvedRulesObject | DatalogRulesObject |

Each agent:
- Validates its upstream object
- Queries for relevant data
- Produces a new Squirrel object with verification context

---

## Two-Level Semantic Search

regulog uses a novel two-level approach for regulation retrieval:

### Level 1: Predicate Signature Matching

Fast, coarse filtering using predicate signatures:

```python
# Extract concepts from query
query = "Can I recommend crypto to elderly client?"
concepts = ["recommend", "cryptocurrency", "client", "elderly"]

# Match to predicate signatures
# Filters 1000s of regulations → ~10 candidates
matches = index.query_by_concepts(concepts, threshold=0.7)
```

### Level 2: Embedding Retrieval

Fine-grained search within Level 1 candidates:

```python
# Within matched regulations, find specific sections
results = embedding_search(query, candidates=level1_matches)
# Returns specific pages, sections, rule references
```

### Combined Scoring

```python
final_score = 0.4 * level1_score + 0.6 * level2_score
```

This hybrid approach achieves:
- **High precision** from predicate matching (Level 1)
- **High recall** from embedding search (Level 2)
- **Fast performance** by filtering before embedding search

---

## Data Flow

### Document Processing Flow

```
PDF → Extract Text → Identify Rules → Parse Structure →
    → Assign Confidence → Create RuleExtractionObject
```

### Multi-Document Flow

```
Doc1 → RuleExtractionObject1 ─┐
Doc2 → RuleExtractionObject2 ─┼→ Aggregate → Detect Conflicts →
Doc3 → RuleExtractionObject3 ─┘      → Resolve → Generate Datalog
```

### Verification Flow

```
Entity Data + Rules → Dual Engine →
    Souffle: Mathematical Proof
    Squirrel: Audit Trail
    → Compare → Compliance Decision
```

---

## Key Principles

### 1. Fail-Safe Verification

Both engines must agree. Disagreement triggers review:

```python
if datalog_result != squirrel_result:
    raise VerificationInconsistency(
        "Engines disagree - manual review required"
    )
```

### 2. Complete Provenance

Every conclusion traces back to source:

```python
provenance = obj.get_provenance(rule_id)
# Returns: source_document, page_number, section_id, confidence
```

### 3. Deterministic derivations

Given the same rules and facts, Datalog always derives the same conclusions, and every conclusion has a derivation:

```datalog
// If this query returns True, there's a proof tree
?- can_recommend("CLIENT_001", "crypto").
```

### 4. Business Usability

Squirrel produces readable output:

```
STEP 1: Knowledge Check
  Client score: 2/5
  Required: 4/5
  Result: FAIL
```

---

## Next Steps

- [Document Processing](document-processing.md) - How documents are processed
- [Compliance Verification](compliance-verification.md) - How verification works
- [Semantic Search](semantic-search.md) - Two-level search explained
