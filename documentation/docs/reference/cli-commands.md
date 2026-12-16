# CLI Commands Reference

Complete reference for regulog command-line tools.

---

## Overview

regulog provides three main CLI commands:

| Command | Description |
|---------|-------------|
| `regulog-process` | Process regulatory documents |
| `regulog-verify` | Verify compliance |
| `regulog-quality` | Evaluate rule set quality |

---

## regulog-process

Process regulatory PDF documents into regulog Rule Format (SRF).

### Usage

```bash
regulog-process <pdf_path> [options]
```

### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `pdf_path` | Yes | Path to the regulatory PDF document |

### Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--output` | `-o` | Auto | Output path for SRF file |
| `--vertical` | `-v` | financial_services | Regulatory vertical |
| `--json` | | False | Output result as JSON |

### Examples

**Basic usage:**
```bash
regulog-process regulations/fca_cobs.pdf
```

**With custom output:**
```bash
regulog-process regulations/fca_cobs.pdf -o ./rules/fca_cobs.srf
```

**Explicit vertical:**
```bash
regulog-process regulations/mica.pdf -v financial_services
```

**JSON output:**
```bash
regulog-process regulations/fca_cobs.pdf --json
```

### Output

**Standard output:**
```
Document processed successfully!
  Output: ./rules/fca_cobs.srf
  Rules: 127
  Time: 12450ms
  Quality: 85% (PASS)
```

**JSON output:**
```json
{
  "srf_file_path": "./rules/fca_cobs.srf",
  "rules_processed": 127,
  "processing_time_ms": 12450,
  "file_size_bytes": 524288,
  "quality_score": 0.85,
  "quality_passed": true
}
```

### Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | Error (file not found, processing failed) |

---

## regulog-verify

Verify compliance using regulog dual-engine verification.

### Usage

```bash
regulog-verify <rule_set> --entity <entity_data> [options]
```

### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `rule_set` | Yes | Path to SRF rule set file |

### Options

| Option | Short | Required | Description |
|--------|-------|----------|-------------|
| `--entity` | `-e` | Yes | Entity data as JSON string or file path |
| `--context` | `-c` | No | Verification context as JSON |
| `--json` | | No | Output result as JSON |

### Entity Data

Entity data can be provided as:

**JSON string:**
```bash
regulog-verify rules/fca.srf -e '{"client_type": "retail", "product": "crypto"}'
```

**JSON file:**
```bash
regulog-verify rules/fca.srf -e client_data.json
```

**Example entity file (client_data.json):**
```json
{
  "client_id": "CLIENT_001",
  "client_type": "retail",
  "knowledge_score": 2,
  "product": "cryptocurrency",
  "amount": 50000
}
```

### Examples

**Basic verification:**
```bash
regulog-verify rules/fca.srf -e '{"client_type": "retail", "product": "bonds"}'
```

**With context:**
```bash
regulog-verify rules/fca.srf \
  -e client.json \
  -c '{"jurisdiction": "UK", "version": "2024.1"}'
```

**JSON output:**
```bash
regulog-verify rules/fca.srf -e client.json --json
```

### Output

**Standard output (compliant):**
```
Verification Result: COMPLIANT
  ID: REGULOG_20251110_115047_82eb28ff
  Time: 5ms
```

**Standard output (non-compliant):**
```
Verification Result: NON-COMPLIANT
  ID: REGULOG_20251110_115047_82eb28ff
  Time: 5ms
  Violations: 2
    - COBS_10_2_1R: Insufficient knowledge score
    - COBS_10_3_2R: Investment amount exceeds limit
```

**JSON output:**
```json
{
  "verification_id": "REGULOG_20251110_115047_82eb28ff",
  "compliance_status": false,
  "violations": [
    {
      "rule_id": "COBS_10_2_1R",
      "reason": "Insufficient knowledge score"
    }
  ],
  "formal_analysis": {...},
  "business_audit": {...},
  "verification_time_ms": 5
}
```

### Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success (verification completed, regardless of result) |
| 1 | Error (file not found, invalid JSON, verification failed) |

---

## regulog-quality

Evaluate the quality of a regulog rule set.

### Usage

```bash
regulog-quality <rule_set> [options]
```

### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `rule_set` | Yes | Path to SRF rule set file |

### Options

| Option | Description |
|--------|-------------|
| `--json` | Output result as JSON |
| `--verbose` | Show detailed quality metrics |

### Examples

**Basic quality check:**
```bash
regulog-quality rules/fca.srf
```

**Verbose output:**
```bash
regulog-quality rules/fca.srf --verbose
```

**JSON output:**
```bash
regulog-quality rules/fca.srf --json
```

### Output

**Standard output:**
```
Quality Evaluation: rules/fca.srf
  Engine initialized: True
  Rust core available: True
```

**Verbose output:**
```
Quality Evaluation: rules/fca.srf
  Engine initialized: True
  Rust core available: True

Configuration:
  Min precision@5: 80%
  Min recall@10: 70%
  Min overall quality: 75%
```

**JSON output:**
```json
{
  "initialized": true,
  "rust_core_available": true,
  "config": {
    "embedding_dimension": 384,
    "min_precision_at_5": 0.8,
    "min_recall_at_10": 0.7,
    "min_overall_quality": 0.75
  },
  "vector_engine": {"available": true},
  "compliance_engine": {"available": true}
}
```

### Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | Error (file not found, evaluation failed) |

---

## Common Patterns

### Pipeline Processing

```bash
# Process document
regulog-process regulations/fca.pdf -o rules/fca.srf

# Check quality
regulog-quality rules/fca.srf

# Verify compliance
regulog-verify rules/fca.srf -e entity.json
```

### Scripting

```bash
#!/bin/bash

# Process all PDFs
for pdf in regulations/*.pdf; do
    name=$(basename "$pdf" .pdf)
    regulog-process "$pdf" -o "rules/${name}.srf" --json > "logs/${name}.json"
done

# Batch verification
for entity in entities/*.json; do
    regulog-verify rules/fca.srf -e "$entity" --json
done
```

### CI/CD Integration

```yaml
# GitHub Actions example
jobs:
  compliance-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2

      - name: Install regulog
        run: pip install regulog

      - name: Verify compliance
        run: |
          regulog-verify rules/fca.srf \
            -e test_entities/client1.json \
            --json > result.json

      - name: Check result
        run: |
          if jq -e '.compliance_status == false' result.json; then
            echo "Compliance check failed"
            exit 1
          fi
```

---

## Environment Variables

CLI commands respect these environment variables:

| Variable | Description |
|----------|-------------|
| `REGULOG_CACHE_DIR` | Default cache directory |
| `REGULOG_LOG_LEVEL` | Logging verbosity |

```bash
export REGULOG_LOG_LEVEL=DEBUG
regulog-process regulations/fca.pdf  # More verbose output
```

---

## Troubleshooting

### Common Errors

**File not found:**
```
Error: PDF file not found: regulations/missing.pdf
```
Check the file path is correct.

**Invalid JSON:**
```
Error: Invalid entity data JSON
```
Verify JSON syntax or check file contents.

**Rule set not found:**
```
Error: Rule set file not found: rules/missing.srf
```
Process the document first with `regulog-process`.

### Debug Mode

Enable debug logging:
```bash
REGULOG_LOG_LEVEL=DEBUG regulog-verify rules/fca.srf -e entity.json
```
