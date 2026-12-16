# regulog-pipeline

Document → rules pipeline for regulog. Multi-agent extraction, aggregation,
conflict resolution, and Datalog synthesis, with queryable Squirrel
verification objects flowing between stages.

## Stages

```
PDFProcessorAgent       --> RuleExtractionObject
RuleAggregatorAgent     --> AggregatedRulesObject
ConflictResolverAgent   --> ResolvedRulesObject
LogicSynthesizerAgent   --> DatalogRulesObject
QualityEvaluatorAgent   --> quality scores + recommendations
```

The `DocumentSetProcessor` coordinates all five stages over a list of
`SourceDocument` instances and emits a `DocumentSetProcessingResult`.

## Verification objects (Squirrel)

Each agent emits a `SquirrelVerificationObject` carrying the data payload,
queryable methods, and a `VerificationContext` (V_Ψ) that the next agent
inspects compositionally:

```python
from regulog_pipeline import RuleExtractionObject

state = extraction_obj.get_verification_state()
if state["verification_context"]["is_valid"]:
    high_conf = extraction_obj.query(lambda r: r.confidence > 0.8)
```

## Dependencies

- `regulog-core` — `Fact`, `Rule`, `ComplianceVerifier`, etc.
- `regulog-search` — `PredicateSignature`, `extract_predicate_signature_from_datalog`.
- Optional: `regulog-llm` — install separately for LLM-driven extraction / resolution.
- Optional: `dspy-ai` (extra `[dspy]`) — legacy DSPy ChainOfThought signatures.

## Install

> **Not yet on PyPI.** Install from a source checkout: `uv sync --all-packages`
> at the repo root, or `pip install -e packages/regulog-pipeline`. The `pip install` lines
> below show the intended package and extras names.

```bash
pip install regulog-pipeline                  # deterministic pipeline
pip install regulog-pipeline[dspy]            # + DSPy ChainOfThought
pip install regulog-pipeline regulog-llm        # + LLM-driven stages
```

## Quick start

```python
import asyncio
from pathlib import Path
from regulog_pipeline import (
    DocumentSetProcessor,
    DocumentSetMetadata,
    SourceDocument,
)

processor = DocumentSetProcessor()
documents = [
    SourceDocument(
        document_id="fca_cobs_9",
        document_title="FCA COBS 9 Suitability",
        document_type="PrimaryRegulation",
        authority="FCA",
        jurisdiction="UK",
        version="2024.1",
        file_path="/docs/fca_cobs_9.pdf",
    ),
]
metadata = DocumentSetMetadata("fca_suite", "financial_services", "UK")
result = asyncio.run(
    processor.process_document_set(documents, metadata, Path("/tmp/out.srf"))
)
print(result.total_rules_generated, "rules,", result.quality_score, "quality")
```
