# Quick Start

!!! warning "Out of date"
    This page predates the current package layout and its commands do not work as written
    ([#19](https://github.com/esploro-group/regulog/issues/19)). Use
    [Try it in a minute](try-it.md) instead.

Get regulog running in 5 minutes.

---

## Setup

```bash
# Clone repository
git clone https://github.com/esploro-group/regulog.git
cd regulog

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install regulog
pip install -e ".[dev]"

# Set Python path
export PYTHONPATH=$(pwd)/python:$PYTHONPATH
```

---

## Basic Usage

### 1. Initialize the Engine

```python
import asyncio
from regulog import RegulogEngine, RegulogConfig

async def main():
    # Create engine with default config
    engine = RegulogEngine()
    await engine.initialize()

    # Check status
    stats = engine.get_stats()
    print(f"Engine initialized: {stats['initialized']}")
    print(f"Rust core available: {stats['rust_core_available']}")

asyncio.run(main())
```

### 2. Process a Document

```python
from regulog import RegulogEngine

async def process_regulation():
    engine = RegulogEngine()

    # Process a regulatory PDF
    result = await engine.process_document(
        pdf_path="regulations/fca_cobs.pdf",
        vertical="financial_services",
        output_path="./rules/fca_cobs.srf"
    )

    print(f"Rules processed: {result.rules_processed}")
    print(f"Quality score: {result.quality_score:.0%}")
    print(f"Output file: {result.srf_file_path}")

asyncio.run(process_regulation())
```

### 3. Verify Compliance

```python
from regulog import RegulogEngine

async def verify_compliance():
    engine = RegulogEngine()
    await engine.initialize()

    # Load the rule set
    await engine.load_rule_set("./rules/fca_cobs.srf")

    # Verify an entity
    result = await engine.verify_compliance(
        entity_data={
            "client_id": "CLIENT_001",
            "client_type": "retail",
            "knowledge_score": 2,
            "product": "cryptocurrency",
            "investment_amount": 50000
        },
        rule_set_path="./rules/fca_cobs.srf"
    )

    print(f"Compliant: {result.compliance_status}")
    print(f"Verification time: {result.verification_time_ms}ms")

    if result.violations:
        print("Violations found:")
        for v in result.violations:
            print(f"  - {v}")

asyncio.run(verify_compliance())
```

---

## Using the CLI

regulog provides command-line tools for common operations:

### Process Documents

```bash
regulog-process regulations/fca_cobs.pdf --output rules/fca_cobs.srf

# With JSON output
regulog-process regulations/fca_cobs.pdf --json
```

### Verify Compliance

```bash
regulog-verify rules/fca_cobs.srf --entity '{"client_type": "retail", "product": "crypto"}'

# From file
regulog-verify rules/fca_cobs.srf --entity client_data.json
```

### Check Quality

```bash
regulog-quality rules/fca_cobs.srf --verbose
```

---

## Run Tests

Verify everything is working:

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test categories
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
```

---

## What Happens Under the Hood

When you verify compliance:

1. **Rule Loading**: SRF file loaded into memory
2. **Entity Analysis**: Extract relevant facts from entity data
3. **Dual-Engine Verification**:
    - Souffle Datalog engine produces mathematical proof
    - Squirrel engine produces business audit trail
4. **Result Aggregation**: Both engines must agree
5. **Response Generation**: Compliance status with explanations

```
Entity Data → [Datalog Engine] → Mathematical Proof ─┐
                                                      ├→ Compliance Decision
Entity Data → [Squirrel Engine] → Audit Trail ───────┘
```

---

## Next Steps

- [First Verification](first-verification.md) - Step-by-step compliance verification walkthrough
- [Core Concepts](../user-guide/core-concepts.md) - Understand the dual-engine architecture
- [RegulogEngine API](../components/regulog-engine.md) - Full API documentation
