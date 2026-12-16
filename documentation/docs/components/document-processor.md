# Document Processor

Multi-document processing coordination for regulog.

---

## Overview

The `DocumentSetProcessor` coordinates processing of multiple regulatory documents with conflict detection and resolution.

```python
from regulog_pipeline import DocumentSetProcessor, SourceDocument, DocumentSetMetadata
```

---

## SourceDocument

Represents a single regulatory document.

```python
from regulog_pipeline import SourceDocument

doc = SourceDocument(
    document_id="fca_cobs_9",
    document_title="FCA COBS Chapter 9",
    document_type="PrimaryRegulation",
    authority="FCA",
    jurisdiction="UK",
    version="2024.1",
    file_path="./regulations/fca_cobs_9.pdf",
    language="en",
    effective_date="2024-01-01"
)
```

### Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `document_id` | str | Yes | Unique identifier |
| `document_title` | str | Yes | Document title |
| `document_type` | str | Yes | Type (see below) |
| `authority` | str | Yes | Issuing authority |
| `jurisdiction` | str | Yes | Geographic jurisdiction |
| `version` | str | No | Document version |
| `file_path` | str | Yes | Path to PDF file |
| `language` | str | No | Language code (default: "en") |
| `effective_date` | str | No | Effective date (ISO format) |

### Document Types

| Type | Description |
|------|-------------|
| `PrimaryRegulation` | Primary regulatory text |
| `GuidanceDocument` | Regulatory guidance |
| `TechnicalStandard` | Technical standards |
| `Directive` | Regulatory directive |
| `Amendment` | Amendment to existing regulation |

### Properties

```python
# Auto-computed SHA-256 hash for integrity
print(doc.content_hash)
# "a1b2c3d4..."
```

---

## DocumentSetMetadata

Metadata for a document set processing job.

```python
from regulog_pipeline import DocumentSetMetadata

metadata = DocumentSetMetadata(
    document_set_id="fca_suitability_2024",
    vertical="financial_services",
    jurisdiction="UK",
    effective_date_range=("2024-01-01", "2024-12-31"),
    update_frequency="quarterly",
    processing_timestamp="2024-01-15T10:30:00Z",
    regulog_version="0.1.0"
)
```

### Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `document_set_id` | str | Yes | Unique set identifier |
| `vertical` | str | Yes | Regulatory vertical |
| `jurisdiction` | str | Yes | Geographic jurisdiction |
| `effective_date_range` | tuple | No | Valid date range |
| `update_frequency` | str | No | How often updated |
| `processing_timestamp` | str | No | When processed |
| `regulog_version` | str | No | regulog version used |

---

## DocumentSetProcessor

Coordinates multi-document processing.

### Basic Usage

```python
from regulog_pipeline import DocumentSetProcessor, SourceDocument, DocumentSetMetadata

processor = DocumentSetProcessor()

# Define documents
documents = [
    SourceDocument(
        document_id="fca_cobs_9",
        document_title="FCA COBS Chapter 9",
        document_type="PrimaryRegulation",
        authority="FCA",
        jurisdiction="UK",
        file_path="./regulations/fca_cobs_9.pdf"
    ),
    SourceDocument(
        document_id="fca_cobs_10",
        document_title="FCA COBS Chapter 10",
        document_type="PrimaryRegulation",
        authority="FCA",
        jurisdiction="UK",
        file_path="./regulations/fca_cobs_10.pdf"
    ),
]

# Define metadata
metadata = DocumentSetMetadata(
    document_set_id="fca_suitability_2024",
    vertical="financial_services",
    jurisdiction="UK"
)

# Process
result = await processor.process_document_set(
    documents=documents,
    metadata=metadata,
    output_path="./rules/fca_suitability.srf"
)

print(f"Total rules: {result.total_rules_generated}")
print(f"Conflicts detected: {result.conflicts_detected}")
print(f"Conflicts resolved: {result.conflicts_resolved}")
print(f"Processing time: {result.processing_time_ms}ms")
```

---

## DocumentSetProcessingResult

Result from document set processing.

```python
@dataclass
class DocumentSetProcessingResult:
    total_rules_generated: int
    conflicts_detected: int
    conflicts_resolved: int
    processing_time_ms: int
    quality_score: float
    srf_file_path: str
```

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `total_rules_generated` | int | Number of rules extracted |
| `conflicts_detected` | int | Number of conflicts found |
| `conflicts_resolved` | int | Number of conflicts resolved |
| `processing_time_ms` | int | Total processing time |
| `quality_score` | float | Overall quality score |
| `srf_file_path` | str | Output SRF file path |

---

## Processing Pipeline

The processor runs a multi-phase pipeline:

```mermaid
graph TB
    A[Phase 1: Extract] --> B[Phase 2: Aggregate]
    B --> C[Phase 3: Resolve]
    C --> D[Phase 4: Quality]
    D --> E[Phase 5: Output]
```

### Phase 1: Rule Extraction

Each document is processed by PDFProcessorAgent:

```python
# Internal processing
for doc in documents:
    extraction = await pdf_processor.process(doc.file_path)
    extractions.append(extraction)
```

### Phase 2: Aggregation

Rules are aggregated across documents:

```python
# Detects overlaps, merges where appropriate
aggregated = await aggregator.process(extractions)
conflicts = aggregated.get_conflicts()
```

### Phase 3: Resolution

Conflicts are resolved:

```python
# Applies resolution strategies
resolved = await resolver.process(aggregated)
```

### Phase 4: Quality Evaluation

Quality is assessed:

```python
# Evaluates coverage, consistency, completeness
quality = await evaluator.process(resolved)
```

### Phase 5: Output Generation

SRF file is generated:

```python
# Generates Datalog + Squirrel code
# Creates vector index
# Writes SRF file
```

---

## Configuration

```python
processor = DocumentSetProcessor(
    pdf_processor=custom_pdf_agent,       # Custom PDF processor
    rule_aggregator=custom_aggregator,    # Custom aggregator
    conflict_resolver=custom_resolver,    # Custom resolver
    quality_evaluator=custom_evaluator    # Custom evaluator
)
```

---

## Error Handling

```python
from regulog.exceptions import (
    DocumentProcessingError,
    ConflictResolutionError,
    QualityThresholdError
)

try:
    result = await processor.process_document_set(docs, meta, output)
except DocumentProcessingError as e:
    print(f"Failed to process document: {e}")
except ConflictResolutionError as e:
    print(f"Could not resolve conflict: {e}")
except QualityThresholdError as e:
    print(f"Quality below threshold: {e}")
```

---

## Progress Tracking

```python
# Add progress callback
async def on_progress(phase: str, progress: float):
    print(f"{phase}: {progress:.0%}")

result = await processor.process_document_set(
    documents=documents,
    metadata=metadata,
    output_path=output,
    progress_callback=on_progress
)
```

Output:
```
extraction: 25%
extraction: 50%
extraction: 75%
extraction: 100%
aggregation: 100%
resolution: 100%
quality: 100%
output: 100%
```
