# Predicate-Signature Index

> **Two-level retrieval: predicate signatures filter for precision, embeddings recover recall.**

This page explains why regulog's retrieval layer is two-level rather than a flat semantic search, and what the predicate-signature index actually is. It is the reference for engineers tuning recall/precision trade-offs or building alternative retrieval backends.

---

## The retrieval problem

A naïve approach to "find regulations relevant to this scenario" is straightforward semantic search:

```
embed(scenario) → top-k cosine similarity → return regulations
```

This works for ~80% of FCA-style queries and falls over on the other 20% in two predictable ways:

| Failure mode | Example | What happens |
| --- | --- | --- |
| **Spurious recall** | Scenario mentions "*risk*" → retrieves dozens of regulations that mention risk in passing but say nothing about the scenario's *actual* triggers (cryptoasset, retail, suitability). | Verifier wastes Datalog cycles on rules that never fire; latency grows; noise enters the audit trail. |
| **Missed precision** | Scenario rephrases regulation language ("*can my client invest in Bitcoin?*" vs *"cryptoasset financial promotion"*). Embedding similarity is mediocre; the actually-binding regulation falls below the cutoff. | Verifier returns "compliant" because the binding rule was never retrieved. Silent failure mode — worst possible outcome. |

Both failures are detectable in retrospect (audit reveals the wrong rules ran or the right rules were absent), but neither is detectable at request time.

---

## The two-level idea

Add a coarse symbolic filter *before* the embedding lookup:

```mermaid
graph LR
    Q[Scenario] --> EX[Concept extractor]
    EX --> S["Predicate signature<br/>{products, client_type, action}"]
    S --> CL[Coarse layer:<br/>predicate-signature index]
    CL -->|candidates| FL[Fine layer:<br/>embedding similarity]
    FL --> Top[top-k regulations]
```

**Coarse layer** — a small index keyed on each regulation's *predicate signature*: the set of logical concepts it constrains. A regulation about cryptoasset risk warnings has signature `{product=crypto, client_type=retail, action=promotion}`. The scenario "*I want to invest £50,000 in Bitcoin*" is reduced to `{product=crypto, client_type=retail, action=invest}` and matches.

**Fine layer** — among the candidates the coarse layer produced, run embedding similarity. Now the embedding space is doing what it does well: ranking semantically similar items inside an already-relevant set, instead of trying to be the sole filter.

The result: high precision (coarse layer eliminates topical mismatches), high recall (fine layer captures rephrasings within the topical set), and explainability (every retrieval can be traced to the predicate features that matched).

---

## What a predicate signature is

A `PredicateSignature` is a small structured descriptor of the logical shape of a regulation:

| Field | Type | Example |
| --- | --- | --- |
| `products` | `set[str]` | `{"crypto", "leveraged"}` |
| `client_types` | `set[str]` | `{"retail"}` |
| `actions` | `set[str]` | `{"financial_promotion", "trade"}` |
| `triggers` | `set[str]` | `{"high_risk", "low_knowledge"}` |
| `obligations` | `set[str]` | `{"warning", "disclosure"}` |

The set semantics are deliberate: a regulation that applies to *both* retail and professional clients has both members in `client_types`; a query specifying retail still matches because `query ∩ regulation` is non-empty.

Two signatures match if their *intersections in every field are non-empty*, with empty fields treated as wildcards. This is intentionally permissive at the coarse layer — the fine layer is what tightens precision. Source: [`verification/predicate_signature.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-search/src/regulog_search/predicate_signature.py).

---

## Why precision before recall

The order matters. Embedding-then-symbolic filtering would also work mathematically, but operationally it is wrong: embedding is the expensive step (model inference, vector search), symbolic matching is the cheap step (set intersection). Doing the cheap step first lets you prune the search space before the expensive one runs, which is why the architecture has the order it does, not the reverse.

A second reason: symbolic filtering is **deterministic and inspectable**. When an audit asks "*why did this query retrieve those rules?*", the answer is a set intersection a human can read. Putting embedding similarity in front of that would put a learned distance metric on the audit path — exactly what regulog exists to avoid.

---

## How the index is built

Indexing happens once per rule-pack release, not per query:

```mermaid
graph LR
    R[Regulation text] --> NLP[Concept extractor:<br/>spaCy + keyword maps]
    NLP --> SIG[PredicateSignature]
    SIG --> IDX[(predicate-signature<br/>inverted index)]
    R --> EMB[Embedding model:<br/>all-MiniLM-L6-v2]
    EMB --> VDB[(zvec collection)]
```

The same rule pack feeds two indexes:

- An **inverted index** keyed on each predicate-signature field — `{"crypto": {reg_id_42, reg_id_88, ...}, ...}`.
- A **vector collection** keyed on the regulation's embedding (the existing `zvec` index).

A query joins them: signature lookup yields a candidate set; the candidate set is passed as a filter to the vector collection. Source: [`verification/two_level_search.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-search/src/regulog_search/two_level.py).

---

## What changes if signatures are wrong

Both layers degrade gracefully:

| Symptom | What's likely wrong | Fix |
| --- | --- | --- |
| Coarse layer returns no candidates → fine layer has nothing to rank → search returns empty. | Concept extractor missed a token (new product type, jurisdiction-specific term). | Extend the concept extractor's keyword map; re-index. |
| Coarse layer returns *too many* candidates → fine layer wastes work but precision still holds. | Signatures too coarse-grained (everything has `client_type=retail`). | Add a discriminating field; don't broaden existing ones. |
| Coarse layer returns the right set but the fine layer ranks the binding regulation low. | Embedding mismatch (paraphrasing, terminology drift). | Fine-tune the embedding model on regulatory text, or expand the coarse layer's `triggers` field to overweight specific tokens. |

The deterministic keyword fallback in [`ZVectorSearchTool._fallback_search`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-search/src/regulog_search/tool.py) provides a third safety net — when zvec is unavailable or returns empty against a populated regulation set, the tool falls back to a simple word-count score over loaded regulations. This is what tests and demos use.

---

## Performance

For an index of ~50,000 regulations (FCA Handbook size):

| Stage | Cold | Warm |
| --- | --- | --- |
| Concept extraction (spaCy) | ~30 ms | ~1 ms (model loaded) |
| Coarse-layer signature lookup | <1 ms | <1 ms |
| Fine-layer embedding lookup (zvec, top-20) | ~5 ms | ~2 ms |
| **End-to-end** | **~35 ms** | **~3 ms** |

The cold path dominates because spaCy model load is one-time. In a long-running service this is amortised; in a serverless deployment use the keyword-fallback path or pre-warm the extractor.

---

## Reading next

- [Architecture Overview](overview.md) — where two-level search sits in the request flow.
- [Dual-Engine Design](dual-engine.md) — why retrieval feeds both engines identically.
- [Components → Two-Level Search](../components/two-level-search.md) — the user-guide-level walkthrough.
- Source: [`predicate_signature.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-search/src/regulog_search/predicate_signature.py), [`two_level_search.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-search/src/regulog_search/two_level.py), [`signature_index.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-search/src/regulog_search/signature_index.py).
