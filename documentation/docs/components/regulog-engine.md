# RegulogEngine

The main entry point for regulog functionality.

---

## Overview

`RegulogEngine` provides the primary interface for document processing, compliance verification, and similarity search.

```python
from regulog import RegulogEngine, RegulogConfig

engine = RegulogEngine()
await engine.initialize()
```

---

## RegulogConfig

Configuration dataclass for the engine.

```python
from regulog import RegulogConfig

config = RegulogConfig(
    # Vector engine configuration
    embedding_dimension=384,
    vector_connectivity=16,
    vector_expansion_add=128,
    vector_expansion_search=64,
    max_search_results=100,
    search_timeout_ms=5,

    # Performance settings
    max_processing_time_ms=30000,   # 30 seconds
    max_verification_time_ms=10,     # 10 milliseconds

    # Quality settings
    min_precision_at_5=0.80,
    min_recall_at_10=0.70,
    min_overall_quality=0.75,

    # File paths (optional, defaults to ~/.regulog/)
    srf_cache_dir=None,
    vector_index_dir=None
)

engine = RegulogEngine(config)
```

### Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `embedding_dimension` | int | 384 | Vector embedding dimension |
| `vector_connectivity` | int | 16 | HNSW connectivity parameter |
| `vector_expansion_add` | int | 128 | HNSW expansion for adding vectors |
| `vector_expansion_search` | int | 64 | HNSW expansion for search |
| `max_search_results` | int | 100 | Maximum search results |
| `search_timeout_ms` | int | 5 | Search timeout in milliseconds |
| `max_processing_time_ms` | int | 30000 | Document processing timeout |
| `max_verification_time_ms` | int | 10 | Verification timeout |
| `min_precision_at_5` | float | 0.80 | Minimum precision@5 threshold |
| `min_recall_at_10` | float | 0.70 | Minimum recall@10 threshold |
| `min_overall_quality` | float | 0.75 | Minimum overall quality score |
| `srf_cache_dir` | Path | ~/.regulog/cache | SRF file cache directory |
| `vector_index_dir` | Path | ~/.regulog/indices | Vector index directory |

---

## Methods

### initialize()

Initialize the regulog engine and underlying Rust core.

```python
async def initialize(self) -> None
```

**Usage:**
```python
engine = RegulogEngine()
await engine.initialize()

# Check initialization
stats = engine.get_stats()
assert stats['initialized'] == True
```

**Notes:**
- Must be called before any other async methods
- Initializes vector engine and compliance engine
- Safe to call multiple times (no-op if already initialized)

---

### process_document()

Process a regulatory PDF document into SRF format.

```python
async def process_document(
    self,
    pdf_path: Union[str, Path],
    vertical: str = "financial_services",
    output_path: Optional[Union[str, Path]] = None
) -> ProcessingResult
```

**Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `pdf_path` | str \| Path | Yes | Path to input PDF |
| `vertical` | str | No | Regulatory vertical (default: "financial_services") |
| `output_path` | str \| Path | No | Output SRF file path (auto-generated if not specified) |

**Returns:** `ProcessingResult`

```python
@dataclass
class ProcessingResult:
    srf_file_path: str
    rules_processed: int
    processing_time_ms: int
    file_size_bytes: int
    quality_score: float
    quality_passed: bool
```

**Usage:**
```python
result = await engine.process_document(
    pdf_path="regulations/fca_cobs.pdf",
    vertical="financial_services",
    output_path="./rules/fca_cobs.srf"
)

print(f"Processed {result.rules_processed} rules")
print(f"Quality: {result.quality_score:.0%}")
```

---

### verify_compliance()

Verify compliance using dual-engine approach.

```python
async def verify_compliance(
    self,
    entity_data: Dict[str, Any],
    rule_set_path: Union[str, Path],
    verification_context: Optional[Dict[str, Any]] = None
) -> VerificationResult
```

**Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `entity_data` | dict | Yes | Entity facts for verification |
| `rule_set_path` | str \| Path | Yes | Path to SRF rule set |
| `verification_context` | dict | No | Additional verification context |

**Returns:** `VerificationResult`

```python
@dataclass
class VerificationResult:
    verification_id: str
    compliance_status: bool
    violations: List[Dict[str, Any]]
    formal_analysis: Dict[str, Any]
    business_audit: Dict[str, Any]
    verification_time_ms: int
```

**Usage:**
```python
result = await engine.verify_compliance(
    entity_data={
        "client_id": "CLIENT_001",
        "client_type": "retail",
        "knowledge_score": 2,
        "product": "cryptocurrency",
        "amount": 50000
    },
    rule_set_path="./rules/fca_suitability.srf",
    verification_context={
        "jurisdiction": "UK",
        "regulation_version": "2024.1"
    }
)

if result.compliance_status:
    print("Compliant")
else:
    print(f"Non-compliant: {len(result.violations)} violations")
```

---

### similarity_search()

Perform similarity search on processed rules.

```python
async def similarity_search(
    self,
    query_text: str,
    rule_set_path: Union[str, Path],
    k: int = 10
) -> List[Dict[str, Any]]
```

**Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `query_text` | str | Yes | Natural language query |
| `rule_set_path` | str \| Path | Yes | Path to SRF rule set |
| `k` | int | No | Number of results (default: 10) |

**Returns:** List of search results

```python
[
    {
        "regulation_id": "COBS_10.2.1R",
        "section_id": "10.2.1",
        "text_excerpt": "...",
        "score": 0.85,
        "page_number": 42
    },
    ...
]
```

**Usage:**
```python
results = await engine.similarity_search(
    query_text="knowledge requirements for cryptocurrency investments",
    rule_set_path="./rules/fca_suitability.srf",
    k=5
)

for r in results:
    print(f"{r['regulation_id']}: {r['score']:.2f}")
```

---

### load_rule_set()

Load a processed rule set for verification.

```python
async def load_rule_set(self, srf_path: Union[str, Path]) -> None
```

**Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `srf_path` | str \| Path | Yes | Path to SRF file |

**Usage:**
```python
await engine.load_rule_set("./rules/fca_suitability.srf")
# Rule set now loaded and ready for verification
```

---

### get_stats()

Get engine statistics.

```python
def get_stats(self) -> Dict[str, Any]
```

**Returns:**
```python
{
    "initialized": True,
    "rust_core_available": True,
    "config": {...},
    "vector_engine": {"available": True},
    "compliance_engine": {"available": True}
}
```

**Usage:**
```python
stats = engine.get_stats()
print(f"Initialized: {stats['initialized']}")
print(f"Rust core: {stats['rust_core_available']}")
```

---

## Convenience Functions

regulog provides module-level convenience functions:

```python
from regulog import (
    process_fca_document,
    verify_financial_compliance,
    search_similar_rules
)

# Process FCA document
result = await process_fca_document(
    "regulations/fca_cobs.pdf",
    output_path="./rules/fca_cobs.srf"
)

# Verify financial compliance
result = await verify_financial_compliance(
    entity_data={"client_type": "retail", ...},
    rule_set_path="./rules/fca_cobs.srf"
)

# Search for rules
results = await search_similar_rules(
    query_text="suitability requirements",
    rule_set_path="./rules/fca_cobs.srf",
    k=10
)
```

---

## Error Handling

```python
from regulog.exceptions import (
    RegulogError,
    EngineNotInitializedError,
    RuleSetNotFoundError,
    VerificationError
)

try:
    result = await engine.verify_compliance(entity, rules)
except EngineNotInitializedError:
    await engine.initialize()
    result = await engine.verify_compliance(entity, rules)
except RuleSetNotFoundError as e:
    print(f"Rule set not found: {e}")
except VerificationError as e:
    print(f"Verification failed: {e}")
```

---

## Rust Core

regulog includes optional Rust extensions for performance:

```python
stats = engine.get_stats()

if stats['rust_core_available']:
    print("Using Rust core for optimal performance")
else:
    print("Running in Python-only mode")
    # Most functionality still works, but slower
```

To enable Rust core:
```bash
cd regulog-core
cargo build --release
pip install maturin
maturin develop --release
```
