# Soufflé Engine Implementation Guide

## Overview

The `SouffleDatalogEngine` provides Datalog execution using the Soufflé compiler, implementing the `DatalogEngine` interface defined in `regulog.runtime.engines`.

**Status**: ✅ **Phase 7 Complete - Basic Implementation Ready**

**Location**: `python/regulog/engines/souffle_engine.py`

---

## Installation

### Install Soufflé

**Linux (Ubuntu/Debian)**:
```bash
sudo apt-get update
sudo apt-get install souffle
```

**macOS**:
```bash
brew install souffle
```

**Verify Installation**:
```bash
souffle --version
# Should output: Soufflé 2.4.1 (or similar)
```

---

## Usage

### Basic Example

```python
from regulog.engines import SouffleDatalogEngine

# Initialize engine
engine = SouffleDatalogEngine()

# Load Datalog rules
await engine.load_rules('''
    parent("Alice", "Bob").
    parent("Bob", "Charlie").

    ancestor(X, Y) :- parent(X, Y).
    ancestor(X, Y) :- parent(X, Z), ancestor(Z, Y).
''')

# Query with proof
proof = await engine.query_with_proof('ancestor("Alice", "Charlie")')

print(f"Result: {proof.result}")  # True
print(f"Query: {proof.query}")
print(f"Derivation steps: {len(proof.derivation)}")
```

### FCA Compliance Example

```python
from regulog.engines import SouffleDatalogEngine

# Initialize
engine = SouffleDatalogEngine()

# Load FCA compliance rules
await engine.load_rules('''
    % Knowledge requirements
    adequate_knowledge(Client, Product) :-
        client_knowledge_score(Client, Product, Score),
        required_knowledge(Product, Required),
        Score >= Required.

    inadequate_knowledge(Client, Product) :-
        client_knowledge_score(Client, Product, Score),
        required_knowledge(Product, Required),
        Score < Required.

    % Violation detection
    fca_violation(Client, "COBS_10_2_1R_knowledge", Product) :-
        inadequate_knowledge(Client, Product),
        recommendation(_, Client, Product, _).

    % Compliance decision
    can_recommend(Firm, Client, Product, Amount) :-
        recommendation(Firm, Client, Product, Amount),
        !fca_violation(Client, _, Product).
''')

# Load client facts
await engine.load_facts([
    'client_knowledge_score("CLIENT_001", "cryptocurrency", 2).',
    'required_knowledge("cryptocurrency", 4).',
    'recommendation("FIRM_XYZ", "CLIENT_001", "cryptocurrency", 50000).',
])

# Check compliance
proof = await engine.query_with_proof(
    'can_recommend("FIRM_XYZ", "CLIENT_001", "cryptocurrency", 50000)'
)

if proof.result:
    print("✓ Recommendation is compliant")
else:
    print("✗ Recommendation violates FCA rules")

    # Get specific violations
    violations = await engine.get_all_violations("fca_violation")
    for v in violations:
        print(f"  Violation: {v}")
```

---

## Features

### 1. Mathematical Proofs

Every query returns a `DatalogProof` with:
- **Query**: The question asked
- **Result**: True/False (mathematically proven)
- **Derivation**: Step-by-step logical proof
- **Facts Used**: Ground facts used in proof
- **Rules Used**: Rules applied in proof

```python
proof = await engine.query_with_proof('suitable("CLIENT_001")')

# Access proof components
print(proof.result)          # True/False
print(proof.derivation)      # List[DerivationStep]
print(proof.facts_used)      # List[str]
print(proof.rules_used)      # List[str]

# Convert to audit format
audit = proof.to_audit_format()
```

### 2. Violation Enumeration

Get all instances of a violation predicate:

```python
violations = await engine.get_all_violations("fca_violation")

# Returns list of tuples:
# [
#   ("CLIENT_001", "COBS_9_2_1R_knowledge", "cryptocurrency"),
#   ("CLIENT_001", "COBS_9_2_1R_risk", "cryptocurrency"),
# ]
```

### 3. Proof Tracking

Enable/disable proof derivation tracking:

```python
# With proof tracking (default)
engine = SouffleDatalogEngine(enable_proof_tracking=True)

# Without (faster for simple queries)
engine = SouffleDatalogEngine(enable_proof_tracking=False)
```

---

## API Reference

### Initialization

```python
SouffleDatalogEngine(
    souffle_path: Optional[str] = None,     # Path to Soufflé binary
    work_dir: Optional[Path] = None,        # Working directory
    enable_proof_tracking: bool = True      # Enable proof derivation
)
```

### Core Methods

#### `load_rules(rules: str)`
Load Datalog rules.

```python
await engine.load_rules('''
    parent("Alice", "Bob").
    ancestor(X, Y) :- parent(X, Y).
''')
```

#### `load_facts(facts: List[str])`
Load fact database.

```python
await engine.load_facts([
    'client_knowledge_score("C1", "crypto", 2).',
    'client_liquid_assets("C1", 65000).',
])
```

#### `query(query: str) -> bool`
Execute query, return True/False.

```python
result = await engine.query('ancestor("Alice", "Bob")')
# Returns: True or False
```

#### `query_with_proof(query: str) -> DatalogProof`
Execute query and return complete proof.

```python
proof = await engine.query_with_proof('can_recommend(...)')
# Returns: DatalogProof object
```

#### `get_all_violations(violation_predicate: str) -> List[tuple]`
Get all instances of a violation predicate.

```python
violations = await engine.get_all_violations("fca_violation")
# Returns: List of tuples
```

#### `clear()`
Clear all loaded rules and facts.

```python
await engine.clear()
```

---

## Testing

### Unit Tests (No Soufflé Required)

```bash
# Run unit tests with mocked Soufflé
python3 -m pytest tests/unit/test_souffle_engine.py -v -k "not integration"
```

### Integration Tests (Requires Soufflé)

```bash
# Run integration tests with real Soufflé
python3 -m pytest tests/unit/test_souffle_engine.py -v -m integration
```

---

## Implementation Details

### How It Works

1. **Rule Loading**: Stores Datalog rules in memory
2. **Fact Loading**: Stores facts as list of strings
3. **Query Execution**:
   - Builds complete Datalog program (rules + facts + query)
   - Writes to temporary file
   - Executes Soufflé compiler
   - Parses output
   - Extracts proof derivation (if enabled)
4. **Cleanup**: Removes temporary files

### Program Generation

For query `ancestor("Alice", "Bob")`, generates:

```datalog
// Rules
parent("Alice", "Bob").
ancestor(X, Y) :- parent(X, Y).

// Facts
... (loaded facts)

// Query
.decl query_result()
query_result() :- ancestor("Alice", "Bob").
.output query_result(IO=stdout)
```

### Proof Extraction

Currently simplified (Phase 7.0). Full implementation in Phase 7.1 will:
- Parse Soufflé's `--explain=provenance` output
- Extract complete derivation trees
- Show step-by-step logical inference

---

## Limitations & Future Work

### Current Limitations

1. **Proof Derivation**: Simplified (shows query result, not full derivation tree)
2. **Performance**: Recompiles program for each query (no caching)
3. **Error Messages**: Basic error handling

### Phase 7.1 Enhancements

- [ ] Full provenance extraction from Soufflé
- [ ] Complete derivation tree parsing
- [ ] Program caching for repeated queries
- [ ] Better error messages with line numbers
- [ ] Performance optimizations

---

## Integration with regulog

### With Compliance Engine

```python
from regulog.runtime import ComplianceEngine
from regulog.engines import SouffleDatalogEngine
from regulog.verification import TwoLevelSemanticSearch

engine = ComplianceEngine(
    semantic_search=TwoLevelSemanticSearch(...),
    datalog_engine=SouffleDatalogEngine(),  # Our engine!
    audit_engine=...,  # Phase 8
    llm_generator=...  # Phase 9
)

result = await engine.verify_compliance(request)
```

### With Generated Code

```python
from regulog.runtime import GeneratedComplianceProof
from regulog.engines import SouffleDatalogEngine

# LLM generates Datalog code (Phase 9)
generated_proof = GeneratedComplianceProof(
    datalog_code=GeneratedDatalogCode(rules="...", ...),
    squirrel_code=...
)

# Execute with Soufflé
datalog_engine = SouffleDatalogEngine()
combined = await generated_proof.execute_with_engines(
    datalog_engine=datalog_engine,
    audit_engine=...,
    facts=[...],
    squirrel_args=[...]
)
```

---

## Troubleshooting

### "Soufflé not found"

Install Soufflé:
```bash
sudo apt-get install souffle  # Linux
brew install souffle          # macOS
```

### "Compilation failed: syntax error"

Check your Datalog syntax:
- Rules must end with `.`
- Variables must start with uppercase
- Strings must be quoted

### "No rules loaded"

Call `load_rules()` before querying:
```python
await engine.load_rules("...")
await engine.query("...")  # OK
```

---

## Examples

See:
- `tests/unit/test_souffle_engine.py` - Unit tests with examples
- `docs/examples/financial-advice-agent.md` - Complete FCA example

---

**Next**: Phase 8 - Squirrel Audit Trail Engine
