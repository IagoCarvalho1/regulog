# Dual-Engine Design

> **Two engines, one verdict, no quorum.** A regulog decision is only valid when both reasoning engines independently agree.

This page explains the rationale for regulog's defining architectural choice and is the reference for engineers building or auditing dual-engine deployments.

---

## The consensus rule

For any verification request `(scenario, client_profile, regulations)`:

1. Engine **A** (Datalog) evaluates the request, producing a set of derived facts and violations *V<sub>A</sub>*.
2. Engine **B** (Squirrel) evaluates the same request *independently*, producing *V<sub>B</sub>*.
3. The result is **valid** iff *V<sub>A</sub> = V<sub>B</sub>*.
4. If they disagree, the system returns *no verdict* — never a "tie-broken" or "best of two" answer. Disagreement is a verification failure that the caller must surface (typically as `engines_consistent=False` in `ComplianceResult` or as a hard exception in production).

> **No quorum.** Disagreement is not a tie to be broken. It is a signal that the request is in a region where one of the engines is incorrect; surfacing it for human review is more valuable than guessing.

This is stricter than majority voting (which would require three engines) and stricter than primary/secondary fallback (which permits the secondary to be ignored). It is the only configuration that gives an auditor the property they actually want: *"if the system returned a verdict, two independent reasoners agreed on it."*

---

## Why two engines, not one?

Two engines guard against three classes of failure that a single engine cannot:

| Failure class | Single-engine outcome | Dual-engine outcome |
| --- | --- | --- |
| **Logic bug in the Datalog encoding** | Wrong verdict, no warning. | Detected if the bug causes Squirrel to disagree. |
| **Edge case in rule synthesis** (the engine derives an unintended fact) | Spurious violation accepted. | Detected if Squirrel does not derive the same violation. |
| **Engine implementation bug** (e.g. forward-chaining never converges) | Hangs or returns partial result. | Detected as a disagreement; the alternative engine has no reason to exhibit the same bug. |

The two engines are intentionally chosen to be *semantically distinct*, not implementation-distinct: re-running the same Datalog evaluator twice would not catch any of the above. The choice of Datalog + Squirrel reflects that distinction:

- **Datalog** is a fixpoint semantics over Horn clauses — it computes the unique minimal model that satisfies a rule set.
- **Squirrel** is a goal-directed audit trace — it follows clause activation in order, producing a derivation tree readable by a human and structurally different from the Datalog model.

Different evaluation strategies, different failure modes.

---

## What "agreement" means precisely

Two evaluators agree when, on the same input:

1. They produce the **same set of violations** (predicate name + arguments). Order does not matter; presence does.
2. They cite the **same regulation IDs**.
3. They emit `proof_id`s derived from the same input fingerprint (so a deterministic check can be made offline).

They are *not* required to produce identical derivation steps — Datalog's chase order and Squirrel's trace order legitimately differ. Agreement is on the verdict, not the path.

---

## How `PythonDatalogBackend` fits

The bundled [`PythonDatalogBackend`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-core/src/regulog_core/backend.py) is a **forward-chaining** evaluator. For dev environments and small production loads it plays both roles (it is fast enough that running it twice with two rule encodings would still be sub-10 ms), but the recommended production topology is:

```mermaid
graph LR
    Verifier --> A["Engine A:<br/>Soufflé Datalog<br/>(fixpoint)"]
    Verifier --> B["Engine B:<br/>Squirrel<br/>(goal-directed trace)"]
    A & B --> Consensus{V_A == V_B?}
    Consensus -->|yes| Verdict[Return ComplianceResult]
    Consensus -->|no| Halt[engines_consistent=False<br/>halt and surface]
```

The verifier already exposes an `engines_consistent: bool` field on `ComplianceResult` for exactly this purpose. The default `True` means "we ran one engine and it produced this verdict"; production deployments wire the consensus check to set it to the real value.

---

## Operational consequences

Three things follow from this design that operators should plan for:

1. **You will get disagreements in early production.** They are typically rule-encoding mismatches (e.g. one engine got an updated rule pack and the other did not). Treat persistent disagreement as a deployment / config drift issue, not a model issue. Have a dashboard for `engines_consistent=False`.
2. **Verification latency is the maximum, not the sum, of the two engines.** Run them in parallel. Soufflé and Squirrel both execute over deterministic facts in <10 ms each; in parallel the consensus check itself dominates only when one engine fails or hangs.
3. **Caching applies per-engine, not per-verifier.** A cache on `ComplianceVerifier.verify` is fine for single-engine deployments. For dual-engine, cache the inputs and the per-engine outputs separately so that an engine update invalidates only its half of the cache.

---

## What a "proof" is, exactly

The `ComplianceResult.proof_id` is a stable identifier of the form:

```
regulog-YYYYMMDD-HHMMSS-<6 hex chars>
```

It uniquely identifies the *input fingerprint* (scenario + profile + regulation set hash + engine versions), not the verdict. Two non-compliant verdicts on different days for different scenarios will have different proof IDs even if their violations look identical. Two identical inputs run twice will (in production deployments) deduplicate to the same proof ID via a content hash — the regulog default implementation uses wall-clock and a UUID fragment, which deployments override for content-addressed proofs.

A proof is replayable when:

- The exact regulation set is preserved (commit hash or content hash of the rule pack).
- The exact engine versions are preserved.
- The exact `ClientProfile` and scenario string are preserved.

Operationally, store these four things alongside the proof ID. With them, an auditor can reproduce the verdict without trusting the system that emitted it.

---

## Reading next

- [Architecture Overview](overview.md) — how the dual-engine fits into the layered structure.
- [Predicate-Signature Index](predicate-signature-index.md) — how retrieval feeds the same regulation set to both engines.
- [Extending regulog → Swap the reasoning backend](extending-regulog.md#2-swap-the-reasoning-backend) — how to plug a non-Datalog engine in as the second reasoner.
- Source: [`backends/python_native.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-core/src/regulog_core/backend.py).
