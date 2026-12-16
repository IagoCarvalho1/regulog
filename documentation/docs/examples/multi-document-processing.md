# Multi-Document Processing

Processing multiple regulatory documents with conflict detection and resolution.

---

## Overview

This example demonstrates processing multiple FCA regulatory documents into a unified rule set.

**Scenario:**
- FCA COBS Chapter 9 (Suitability)
- FCA COBS Chapter 10 (Appropriateness)
- FCA Guidance Notes

---

## Setup

```python
from regulog import (
    DocumentSetProcessor,
    SourceDocument,
    DocumentSetMetadata
)

# Define source documents
documents = [
    SourceDocument(
        document_id="fca_cobs_9",
        document_title="FCA COBS Chapter 9 - Suitability",
        document_type="PrimaryRegulation",
        authority="FCA",
        jurisdiction="UK",
        version="2024.1",
        file_path="./regulations/fca_cobs_9.pdf"
    ),
    SourceDocument(
        document_id="fca_cobs_10",
        document_title="FCA COBS Chapter 10 - Appropriateness",
        document_type="PrimaryRegulation",
        authority="FCA",
        jurisdiction="UK",
        version="2024.1",
        file_path="./regulations/fca_cobs_10.pdf"
    ),
    SourceDocument(
        document_id="fca_guidance_suitability",
        document_title="FCA Guidance on Suitability Requirements",
        document_type="GuidanceDocument",
        authority="FCA",
        jurisdiction="UK",
        version="2024.1",
        file_path="./regulations/fca_guidance_suitability.pdf"
    )
]

# Define metadata
metadata = DocumentSetMetadata(
    document_set_id="fca_suitability_complete_2024",
    vertical="financial_services",
    jurisdiction="UK",
    effective_date_range=("2024-01-01", "2024-12-31"),
    update_frequency="quarterly"
)
```

---

## Processing

```python
from regulog_pipeline import DocumentSetProcessor

processor = DocumentSetProcessor()

# Process with progress tracking
async def on_progress(phase: str, progress: float):
    print(f"{phase}: {progress:.0%}")

result = await processor.process_document_set(
    documents=documents,
    metadata=metadata,
    output_path="./rules/fca_complete.srf",
    progress_callback=on_progress
)

print(f"\nProcessing Complete!")
print(f"Total rules: {result.total_rules_generated}")
print(f"Conflicts detected: {result.conflicts_detected}")
print(f"Conflicts resolved: {result.conflicts_resolved}")
print(f"Quality score: {result.quality_score:.0%}")
print(f"Time: {result.processing_time_ms}ms")
```

**Output:**
```
extraction: 33%
extraction: 67%
extraction: 100%
aggregation: 100%
resolution: 100%
quality: 100%
output: 100%

Processing Complete!
Total rules: 247
Conflicts detected: 12
Conflicts resolved: 10
Quality score: 87%
Time: 45230ms
```

---

## Conflict Detection

View detected conflicts:

```python
from regulog_pipeline.agents import RuleAggregatorAgent

# Run aggregation separately to inspect conflicts
aggregator = RuleAggregatorAgent(vertical="financial_services")

# Get extraction objects
extractions = []
for doc in documents:
    extraction = await pdf_processor.process(doc.file_path)
    extractions.append(extraction)

# Aggregate
aggregated = await aggregator.process(extractions)

# Inspect conflicts
for conflict in aggregated.get_conflicts():
    print(f"\nConflict: {conflict.conflict_id}")
    print(f"Type: {conflict.conflict_type}")
    print(f"Rules: {conflict.conflicting_rule_ids}")
    print(f"Description: {conflict.description}")
    print(f"Manual review: {conflict.requires_manual_review}")
```

**Example Conflict:**
```
Conflict: CONF_003
Type: threshold_mismatch
Rules: ['COBS_9_2_1R', 'GUIDANCE_2_1']
Description: Knowledge threshold differs: COBS requires 4/5,
             Guidance suggests 3/5 for low-risk products
Manual review: False
```

---

## Conflict Resolution

View how conflicts are resolved:

```python
from regulog_pipeline.agents import ConflictResolverAgent

resolver = ConflictResolverAgent(vertical="financial_services")
resolved = await resolver.process(aggregated)

for resolution in resolved.conflict_resolutions:
    print(f"\nResolved: {resolution.conflict_id}")
    print(f"Strategy: {resolution.resolution_strategy}")
    print(f"Chosen: {resolution.chosen_rule_id}")
    print(f"Discarded: {resolution.discarded_rule_ids}")
    print(f"Rationale: {resolution.resolution_rationale}")
    print(f"Confidence: {resolution.confidence_score:.0%}")
```

**Example Resolution:**
```
Resolved: CONF_003
Strategy: hierarchy
Chosen: COBS_9_2_1R
Discarded: ['GUIDANCE_2_1']
Rationale: Primary regulation (COBS) takes precedence over guidance
           document. The stricter threshold (4/5) applies.
Confidence: 95%
```

---

## Quality Evaluation

Evaluate the final rule set quality:

```python
from regulog_pipeline.agents import QualityEvaluatorAgent

evaluator = QualityEvaluatorAgent(vertical="financial_services")
quality = await evaluator.process(resolved)

print("Quality Metrics:")
print(f"  Coverage: {quality.coverage_score:.0%}")
print(f"  Consistency: {quality.consistency_score:.0%}")
print(f"  Completeness: {quality.completeness_score:.0%}")
print(f"  Overall: {quality.overall_score:.0%}")

if quality.issues:
    print("\nIssues Found:")
    for issue in quality.issues:
        print(f"  - {issue}")
```

**Output:**
```
Quality Metrics:
  Coverage: 92%
  Consistency: 88%
  Completeness: 85%
  Overall: 87%

Issues Found:
  - 2 conflicts require manual review
  - Section 10.3 has low coverage (65%)
  - 5 rules have confidence below 0.7
```

---

## Using the Output

Load and use the processed rule set:

```python
from regulog import RegulogEngine

engine = RegulogEngine()
await engine.initialize()
await engine.load_rule_set("./rules/fca_complete.srf")

# Verify compliance
result = await engine.verify_compliance(
    entity_data={
        "client_id": "CLIENT_001",
        "client_type": "retail",
        "knowledge_score": 3,
        "product": "structured_product",
        "amount": 25000
    },
    rule_set_path="./rules/fca_complete.srf"
)

print(f"Compliant: {result.compliance_status}")

# Search for relevant rules
results = await engine.similarity_search(
    query_text="knowledge requirements for complex products",
    rule_set_path="./rules/fca_complete.srf",
    k=5
)

for r in results:
    print(f"{r['regulation_id']}: {r['score']:.2f}")
```

---

## Complete Pipeline Script

```python
#!/usr/bin/env python
"""
Multi-document processing pipeline for FCA regulations.
"""

import asyncio
from pathlib import Path
from regulog import (
    DocumentSetProcessor,
    SourceDocument,
    DocumentSetMetadata,
    RegulogEngine
)

async def main():
    # 1. Define documents
    regulations_dir = Path("./regulations")
    documents = [
        SourceDocument(
            document_id="fca_cobs_9",
            document_title="FCA COBS Chapter 9",
            document_type="PrimaryRegulation",
            authority="FCA",
            jurisdiction="UK",
            file_path=str(regulations_dir / "fca_cobs_9.pdf")
        ),
        SourceDocument(
            document_id="fca_cobs_10",
            document_title="FCA COBS Chapter 10",
            document_type="PrimaryRegulation",
            authority="FCA",
            jurisdiction="UK",
            file_path=str(regulations_dir / "fca_cobs_10.pdf")
        ),
    ]

    metadata = DocumentSetMetadata(
        document_set_id="fca_2024",
        vertical="financial_services",
        jurisdiction="UK"
    )

    # 2. Process
    processor = DocumentSetProcessor()
    result = await processor.process_document_set(
        documents=documents,
        metadata=metadata,
        output_path="./rules/fca_2024.srf"
    )

    print(f"Processed {result.total_rules_generated} rules")
    print(f"Quality: {result.quality_score:.0%}")

    # 3. Verify ready for use
    engine = RegulogEngine()
    await engine.initialize()
    await engine.load_rule_set("./rules/fca_2024.srf")

    stats = engine.get_stats()
    print(f"Engine ready: {stats['initialized']}")

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Best Practices

### 1. Document Order Matters

Process primary regulations before guidance:

```python
documents = [
    # Primary first
    SourceDocument(..., document_type="PrimaryRegulation"),
    SourceDocument(..., document_type="PrimaryRegulation"),
    # Guidance second
    SourceDocument(..., document_type="GuidanceDocument"),
]
```

### 2. Version Tracking

Use consistent versioning:

```python
metadata = DocumentSetMetadata(
    document_set_id="fca_2024_v1",
    ...
)

# Later update:
metadata = DocumentSetMetadata(
    document_set_id="fca_2024_v2",
    ...
)
```

### 3. Quality Thresholds

Set appropriate quality thresholds:

```python
from regulog import RegulogConfig

config = RegulogConfig(
    min_overall_quality=0.80,  # Fail if below 80%
)
```

### 4. Manual Review

Handle items requiring review:

```python
unresolved = resolved.get_unresolved_conflicts()
if unresolved:
    print(f"{len(unresolved)} conflicts need manual review")
    for conflict in unresolved:
        # Log for human review
        log_for_review(conflict)
```

---

## Next Steps

- [FCA Compliance Bot](fca-compliance-bot.md) - Use rules for compliance bot
- [Document Processor API](../components/document-processor.md) - Full API reference
