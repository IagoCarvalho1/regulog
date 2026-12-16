# Backends

> Reasoning backends produce a `DatalogProof` from facts and rules. The bundled `PythonDatalogBackend` is the default; this page is its API reference and the contract any custom backend must satisfy.

Source: [`regulog/backends/python_native.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-core/src/regulog_core/backend.py).

---

## `Fact`

A ground fact: `predicate_name(arg1, arg2, ...)`. Hashable, set-friendly.

```python
@dataclass
class Fact:
    predicate: str
    args: Tuple[str, ...]
```

Construction:

```python
from regulog_core import Fact

f = Fact("client_profile", ("3", "50000", "35", "medium", "retail"))
str(f)   # 'client_profile("3", "50000", "35", "medium", "retail").'
```

Equality and hashing are based on `(predicate, args)`. Strings are the only argument type — numerical values are stringified at fact-construction time so the inference engine can do straight literal unification.

---

## `Rule`

A Horn clause: `head :- body1, body2, ...`.

```python
@dataclass
class Rule:
    head: Fact
    body: List[Fact]
    source: str = ""        # optional: regulation ID for provenance
```

Variables are uppercase first-letter strings (`"CLIENT"`, `"AMOUNT"`); constants are lowercase. The matcher unifies variables against fact arguments and rejects substitutions that bind the same variable to different values across the rule body.

```python
Rule(
    head=Fact("violation_crypto", ("CLIENT",)),
    body=[
        Fact("is_high_risk", ("true",)),
        Fact("is_retail", ("true",)),
    ],
)
```

---

## `DatalogProof`

The result of running inference. Returned by `PythonDatalogBackend.run()`.

```python
@dataclass
class DatalogProof:
    facts: Set[Fact]                              # original ground facts
    derived_facts: Set[Fact]                      # facts produced by rules
    violations: List[Dict[str, Any]]              # derived facts whose predicate starts with "violation"
    derivation_steps: List[Dict[str, Any]]        # ordered trace of rule firings
```

Each violation is a dict:

```python
{"predicate": "violation_crypto", "args": ["CLIENT"],
 "message": "Violation: violation_crypto(CLIENT)"}
```

Each derivation step records the rule, the substitution that fired it, and the derived fact:

```python
{"rule": "violation_crypto(CLIENT) :- is_high_risk(true), is_retail(true).",
 "substitution": {"CLIENT": "CLIENT"},
 "derived": "violation_crypto(CLIENT)."}
```

`DatalogProof.to_dict()` produces a JSON-serialisable form for storage / audit.

---

## `PythonDatalogBackend`

Pure-Python forward-chaining evaluator. No external dependencies.

```python
class PythonDatalogBackend:
    facts: Set[Fact]
    rules: List[Rule]
    max_iterations: int = 1000
```

### Adding inputs

| Method | Description |
| --- | --- |
| `add_fact(fact: Fact) -> None` | Add one ground fact. |
| `add_facts(facts: List[Fact]) -> None` | Add many. |
| `add_rule(rule: Rule) -> None` | Add a Horn clause. |
| `parse(program: str) -> None` | Parse a string Datalog program — handles both facts and rules; one statement per line. |

### Running inference

```python
backend = PythonDatalogBackend()
backend.add_fact(Fact("is_high_risk", ("true",)))
backend.add_fact(Fact("is_retail", ("true",)))
backend.add_rule(Rule(
    head=Fact("violation_crypto", ("CLIENT",)),
    body=[Fact("is_high_risk", ("true",)), Fact("is_retail", ("true",))],
))
proof = backend.run()
print(proof.violations)               # [{...}]
print(proof.derivation_steps)         # [{...}]
```

`run()` runs forward-chaining iterations until no new facts are derived, or until `max_iterations` is hit. The default cap of 1000 is sufficient for any rule set regulog generates from a regulation; raise it if you author rule sets manually with deep transitive chains.

### Querying

```python
results = backend.query("violation_crypto", "CLIENT")
```

Returns `List[Fact]` matching `predicate(args)` where lowercase args are constants and uppercase args are wildcards. Useful for verifying specific facts without parsing `proof.derived_facts`.

### Datalog dialect

The bundled parser supports:

- Facts: `predicate(arg1, arg2).`
- Rules: `head(...) :- body1(...), body2(...).`
- Comments: lines starting with `%`
- String args: with or without quotes (`predicate("foo")` ≡ `predicate(foo)`)

It does **not** support:

- Negation (`not body(...)`).
- Aggregation (`count`, `sum`).
- Stratified rules.
- Anonymous variables (`_`).

For features beyond Horn clauses, plug in Soufflé as the engine via the [extension contract](../architecture/extending-regulog.md#2-swap-the-reasoning-backend).

### Performance

| Operation | Typical |
| --- | --- |
| `add_fact` / `add_rule` | <0.001 ms |
| `run()` over 50 facts and 20 rules | 1–2 ms |
| `run()` over 5,000 facts and 200 rules | 50–100 ms |

The matcher is `O(facts × rules × body_length)` per iteration. For rule sets larger than that, the right answer is Soufflé, not optimisation of `PythonDatalogBackend`.

---

## Custom backend contract

Any class with the following methods can be substituted into `ComplianceVerifier._run_datalog_verification` (see [Extending regulog → Swap the reasoning backend](../architecture/extending-regulog.md#2-swap-the-reasoning-backend)):

| Method | Required | Purpose |
| --- | --- | --- |
| `add_fact(Fact)` | ✓ | Add one ground fact |
| `add_facts(List[Fact])` | ✓ | Add many |
| `add_rule(Rule)` | ✓ | Add a clause |
| `parse(str)` | ✗ | Optional convenience |
| `run() -> DatalogProof` | ✓ | Run inference |

The `Fact`, `Rule`, and `DatalogProof` types are the cross-backend interchange format — they live in `regulog.backends.python_native` and any backend should import from there rather than redefining.

---

## Reading next

- [Architecture → Dual-Engine Design](../architecture/dual-engine.md) — why the proof shape matters across two engines.
- [Architecture → Extending regulog](../architecture/extending-regulog.md#2-swap-the-reasoning-backend) — replacing the backend.
- [User Guide → Compliance Verification](../user-guide/compliance-verification.md).
