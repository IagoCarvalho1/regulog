# Configuration Reference

Complete reference for regulog configuration options.

---

## RegulogConfig

Main configuration class for the regulog engine.

```python
from regulog import RegulogConfig

config = RegulogConfig(
    # Vector engine
    embedding_dimension=384,
    vector_connectivity=16,
    vector_expansion_add=128,
    vector_expansion_search=64,
    max_search_results=100,
    search_timeout_ms=5,

    # Performance
    max_processing_time_ms=30000,
    max_verification_time_ms=10,

    # Quality
    min_precision_at_5=0.80,
    min_recall_at_10=0.70,
    min_overall_quality=0.75,

    # Paths
    srf_cache_dir=None,
    vector_index_dir=None
)
```

---

## Vector Engine Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `embedding_dimension` | int | 384 | Dimension of embedding vectors |
| `vector_connectivity` | int | 16 | HNSW M parameter (higher = more accurate, slower) |
| `vector_expansion_add` | int | 128 | HNSW ef_construction (higher = better index quality) |
| `vector_expansion_search` | int | 64 | HNSW ef_search (higher = more accurate search) |
| `max_search_results` | int | 100 | Maximum results returned from vector search |
| `search_timeout_ms` | int | 5 | Timeout for vector search operations |

### Tuning Vector Search

**For accuracy:**
```python
config = RegulogConfig(
    vector_connectivity=32,        # Higher M
    vector_expansion_add=256,      # Higher ef_construction
    vector_expansion_search=128    # Higher ef_search
)
```

**For speed:**
```python
config = RegulogConfig(
    vector_connectivity=8,         # Lower M
    vector_expansion_add=64,       # Lower ef_construction
    vector_expansion_search=32     # Lower ef_search
)
```

---

## Performance Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `max_processing_time_ms` | int | 30000 | Maximum time for document processing (30s) |
| `max_verification_time_ms` | int | 10 | Maximum time for verification (10ms) |

### Real-time Requirements

For real-time verification:
```python
config = RegulogConfig(
    max_verification_time_ms=10,   # Strict 10ms limit
    search_timeout_ms=5            # Fast search
)
```

For batch processing:
```python
config = RegulogConfig(
    max_verification_time_ms=1000,  # Allow 1 second
    search_timeout_ms=100           # More thorough search
)
```

---

## Quality Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `min_precision_at_5` | float | 0.80 | Minimum precision@5 for retrieval |
| `min_recall_at_10` | float | 0.70 | Minimum recall@10 for retrieval |
| `min_overall_quality` | float | 0.75 | Minimum overall quality score |

### Quality Thresholds

**Strict quality:**
```python
config = RegulogConfig(
    min_precision_at_5=0.90,
    min_recall_at_10=0.85,
    min_overall_quality=0.85
)
```

**Relaxed quality (development):**
```python
config = RegulogConfig(
    min_precision_at_5=0.60,
    min_recall_at_10=0.50,
    min_overall_quality=0.50
)
```

---

## Path Settings

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `srf_cache_dir` | Path | ~/.regulog/cache | Directory for SRF file cache |
| `vector_index_dir` | Path | ~/.regulog/indices | Directory for vector indices |

### Custom Paths

```python
from pathlib import Path

config = RegulogConfig(
    srf_cache_dir=Path("/data/regulog/cache"),
    vector_index_dir=Path("/data/regulog/indices")
)
```

---

## Environment Variables

regulog respects these environment variables:

| Variable | Description |
|----------|-------------|
| `REGULOG_CACHE_DIR` | Override default cache directory |
| `REGULOG_LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `REGULOG_RUST_CORE` | Path to Rust core library |

```bash
export REGULOG_CACHE_DIR=/data/regulog
export REGULOG_LOG_LEVEL=DEBUG
```

---

## Logging Configuration

Configure structured logging:

```python
from regulog import init_logging

# Basic setup
init_logging(level="INFO")

# With JSON output
init_logging(level="DEBUG", json_output=True)

# To file
init_logging(
    level="INFO",
    log_file="/var/log/regulog/regulog.log"
)
```

### Log Levels

| Level | Description |
|-------|-------------|
| DEBUG | Detailed debugging information |
| INFO | General operational messages |
| WARNING | Warning messages |
| ERROR | Error messages |

---

## Agent Configuration

### PDFProcessorAgent

```python
from regulog_pipeline.agents import PDFProcessorAgent

agent = PDFProcessorAgent(
    vertical="financial_services",
    confidence_threshold=0.5,  # Minimum rule confidence
    extract_metadata=True,     # Extract document metadata
    max_rules_per_page=50      # Limit rules per page
)
```

### RuleAggregatorAgent

```python
from regulog_pipeline.agents import RuleAggregatorAgent

agent = RuleAggregatorAgent(
    vertical="financial_services",
    similarity_threshold=0.85,  # Threshold for rule merging
    detect_conflicts=True,      # Enable conflict detection
    merge_similar=True          # Merge similar rules
)
```

### ConflictResolverAgent

```python
from regulog_pipeline.agents import ConflictResolverAgent

agent = ConflictResolverAgent(
    vertical="financial_services",
    escalate_threshold=0.3,    # Confidence below this triggers manual review
    resolution_strategies=[     # Strategies to apply
        "hierarchy",
        "recency",
        "specificity"
    ]
)
```

---

## Configuration Files

### pyproject.toml

regulog settings in pyproject.toml:

```toml
[tool.regulog]
default_vertical = "financial_services"
cache_dir = "~/.regulog/cache"
log_level = "INFO"

[tool.regulog.quality]
min_precision_at_5 = 0.80
min_recall_at_10 = 0.70
min_overall_quality = 0.75

[tool.regulog.performance]
max_verification_time_ms = 10
max_processing_time_ms = 30000
```

### .env

Environment-specific settings:

```bash
# .env
REGULOG_CACHE_DIR=/data/regulog
REGULOG_LOG_LEVEL=INFO
OPENAI_API_KEY=sk-...  # For LLM features
```

---

## Configuration Precedence

Settings are applied in this order (later overrides earlier):

1. Default values
2. pyproject.toml
3. Environment variables
4. RegulogConfig constructor arguments

```python
# Constructor overrides everything
config = RegulogConfig(
    max_verification_time_ms=5  # This wins
)
```

---

## Validation

Configuration is validated on construction:

```python
try:
    config = RegulogConfig(
        embedding_dimension=-1  # Invalid
    )
except ValueError as e:
    print(f"Invalid config: {e}")
```

### Validation Rules

- `embedding_dimension` must be > 0
- `vector_connectivity` must be > 0
- Thresholds must be between 0.0 and 1.0
- Timeouts must be > 0
