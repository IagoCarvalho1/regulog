# Squirrel Verification Objects

Structured data containers for compositional verification between agents.

---

## Overview

Squirrel Verification Objects follow the structure `S = <D, M, V_Ψ>`:

| Component | Symbol | Description |
|-----------|--------|-------------|
| Data | **D** | Primary data payload |
| Methods | **M** | Queryable methods |
| Verification | **V_Ψ** | Verification context with correctness predicates |

---

## Base Class: SquirrelVerificationObject

All verification objects inherit from this base:

```python
from regulog_pipeline.objects import SquirrelVerificationObject

class SquirrelVerificationObject:
    def query(self, predicate: Callable) -> List[Any]
    def validate(self) -> bool
    def get_verification_state(self) -> Dict[str, Any]
    def get_provenance(self, item_id: str) -> Dict[str, Any]
```

### Common Methods

| Method | Description |
|--------|-------------|
| `query(predicate)` | Filter data using a predicate function |
| `validate()` | Check if object passes all validation rules |
| `get_verification_state()` | Get verification context |
| `get_provenance(id)` | Get source tracking for an item |

---

## RuleExtractionObject

Output from PDFProcessorAgent containing extracted rules.

### Constructor

```python
from regulog_pipeline.objects import RuleExtractionObject, ExtractedRule

rules = [
    ExtractedRule(
        rule_id="R001",
        rule_text="Firms must assess client knowledge",
        rule_type="mandatory",
        confidence=0.95,
        source_document="fca_cobs.pdf",
        page_number=42,
        section_id="10.2.1",
        modal_verb="must"
    )
]

obj = RuleExtractionObject(
    rules=rules,
    metadata={"document_version": "2024.1"},
    agent_name="PDFProcessorAgent"
)
```

### ExtractedRule Fields

| Field | Type | Description |
|-------|------|-------------|
| `rule_id` | str | Unique identifier |
| `rule_text` | str | Full text of the rule |
| `rule_type` | str | "mandatory", "recommendation", "prohibition" |
| `confidence` | float | Extraction confidence (0.0-1.0) |
| `source_document` | str | Source PDF path |
| `page_number` | int | Page where rule appears |
| `section_id` | str | Section identifier |
| `modal_verb` | str | "must", "should", "may" |
| `entities` | List[str] | Extracted entities |
| `conditions` | List[str] | Rule conditions |
| `dependencies` | List[str] | Related rule IDs |

### Methods

```python
# Query by confidence
high_conf = obj.query(lambda r: r.confidence > 0.8)

# Query by type
mandatory = obj.get_rules_by_type("mandatory")

# Query by confidence threshold
good_rules = obj.get_rules_by_confidence(0.7)

# Check provenance
all_sourced = obj.all_have_sources()

# Get verification state
state = obj.get_verification_state()
# Returns: {'data_count': 10, 'verification_context': {...}}

# Get provenance for a rule
provenance = obj.get_provenance("R001")
# Returns: {'source_document': 'fca_cobs.pdf', 'page_number': 42, ...}
```

---

## AggregatedRulesObject

Output from RuleAggregatorAgent with cross-document aggregation.

### Constructor

```python
from regulog_pipeline.objects import AggregatedRulesObject, AggregatedRule, RuleConflict

rules = [
    AggregatedRule(
        aggregated_rule_id="AGG_001",
        rule_text="Firms must assess client knowledge",
        source_documents={"fca_cobs.pdf", "fca_guidance.pdf"},
        is_merged=True,
        merge_strategy="latest_version",
        confidence=0.92
    )
]

conflicts = [
    RuleConflict(
        conflict_id="CONF_001",
        conflicting_rule_ids=["R001", "R002"],
        conflict_type="threshold_mismatch",
        description="Different knowledge thresholds",
        requires_manual_review=False
    )
]

obj = AggregatedRulesObject(
    rules=rules,
    conflicts=conflicts,
    metadata={"aggregation_timestamp": "2024-01-15T10:30:00Z"},
    upstream_object=extraction_object
)
```

### AggregatedRule Fields

| Field | Type | Description |
|-------|------|-------------|
| `aggregated_rule_id` | str | Aggregated rule identifier |
| `rule_text` | str | Rule text (possibly merged) |
| `source_documents` | Set[str] | Source document set |
| `is_merged` | bool | Whether rule was merged |
| `merge_strategy` | str | Strategy used for merging |
| `confidence` | float | Aggregated confidence |

### RuleConflict Fields

| Field | Type | Description |
|-------|------|-------------|
| `conflict_id` | str | Conflict identifier |
| `conflicting_rule_ids` | List[str] | IDs of conflicting rules |
| `conflict_type` | str | Type of conflict |
| `description` | str | Conflict description |
| `requires_manual_review` | bool | Needs human review |

### Methods

```python
# Query rules
merged = obj.query(lambda r: r.is_merged)

# Get conflicts
conflicts = obj.get_conflicts()

# Get rules by confidence
high_conf = obj.get_rules_by_confidence(0.85)

# Validation
is_valid = obj.validate()
```

---

## ResolvedRulesObject

Output from ConflictResolverAgent with resolved conflicts.

### Constructor

```python
from regulog_pipeline.objects import ResolvedRulesObject, ResolvedRule, ConflictResolution

rules = [
    ResolvedRule(
        resolved_rule_id="RES_001",
        source_aggregated_id="AGG_001",
        rule_text="Firms must assess client knowledge",
        is_final=True,
        confidence_score=0.95
    )
]

resolutions = [
    ConflictResolution(
        conflict_id="CONF_001",
        chosen_rule_id="R001",
        discarded_rule_ids=["R002"],
        resolution_rationale="Primary regulation takes precedence",
        confidence_score=0.88,
        requires_manual_review=False
    )
]

obj = ResolvedRulesObject(
    rules=rules,
    conflict_resolutions=resolutions,
    metadata={"resolver_version": "1.0"},
    upstream_object=aggregated_object
)
```

### ResolvedRule Fields

| Field | Type | Description |
|-------|------|-------------|
| `resolved_rule_id` | str | Resolved rule identifier |
| `source_aggregated_id` | str | Source aggregated rule ID |
| `rule_text` | str | Final rule text |
| `is_final` | bool | Resolution is final |
| `confidence_score` | float | Resolution confidence |

### ConflictResolution Fields

| Field | Type | Description |
|-------|------|-------------|
| `conflict_id` | str | Original conflict ID |
| `chosen_rule_id` | str | Selected rule |
| `discarded_rule_ids` | List[str] | Rejected rules |
| `resolution_rationale` | str | Reason for resolution |
| `confidence_score` | float | Resolution confidence |
| `requires_manual_review` | bool | Needs human review |

### Methods

```python
# Get resolution for a rule
resolution = obj.get_resolution_for_rule("RES_001")

# Get unresolved conflicts
unresolved = obj.get_unresolved_conflicts()

# Query
final_rules = obj.query(lambda r: r.is_final)
```

---

## DatalogRulesObject

Output from LogicSynthesizerAgent with Datalog rules.

### Constructor

```python
from regulog_pipeline.objects import DatalogRulesObject

obj = DatalogRulesObject(
    datalog_program="""
        can_recommend(ClientId, ProductId) :-
            client_knowledge(ClientId, ProductId, Score),
            Score >= 4.
    """,
    predicate_signatures=[...],
    metadata={"synthesizer_version": "1.0"},
    upstream_object=resolved_object
)
```

### Methods

```python
# Get complete Datalog program
program = obj.get_datalog_program()

# Get predicate signatures for indexing
signatures = obj.get_predicate_signatures()

# Generate Squirrel audit code
squirrel_code = obj.to_squirrel_code()

# Validation
is_valid = obj.validate()
```

---

## Compositional Verification Pattern

Use objects together in a pipeline:

```python
# Downstream agent validates and queries upstream
def process(self, upstream: SquirrelVerificationObject):
    # 1. Validate upstream
    if not upstream.validate():
        raise ValidationError("Upstream validation failed")

    # 2. Get upstream state
    state = upstream.get_verification_state()

    # 3. Query for high-quality data
    quality_items = upstream.query(lambda x: x.confidence > 0.8)

    # 4. Process and create new object
    return NewObject(
        data=processed_data,
        metadata={'upstream_summary': state},
        upstream_object=upstream
    )
```

---

## Validation Rules

All objects must pass validation:

1. **Non-empty metadata**: `metadata` dict must have at least one field
2. **Upstream validity**: If `upstream_object` exists, it must be valid
3. **Data integrity**: All required fields must be present

```python
# Check validation
if obj.validate():
    # Safe to use
    process(obj)
else:
    # Handle invalid object
    raise ValidationError("Object failed validation")
```
