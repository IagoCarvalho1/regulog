# regulog-core

> The verification kernel of [regulog](https://github.com/esploro-group/regulog). Pure-Python, no ML dependencies, sub-second cold start.

`regulog-core` is the embedding-friendly heart of the regulog toolkit: a forward-chaining Datalog backend, a framework-agnostic `ComplianceVerifier`, the proof types that flow through every adapter, and the rule-pack provenance primitives (content hashing, persistence, replay).

If you only need to **verify** compliance — not ingest PDFs, not run framework adapters, not retrieve regulations from a vector index — install this package alone. It pulls in `pydantic` and `structlog` and nothing else.

## Install

> **Not yet on PyPI.** Install from a source checkout: `uv sync --all-packages`
> at the repo root, or `pip install -e packages/regulog-core`. The `pip install` lines
> below show the intended package and extras names.

```bash
pip install regulog-core
```

## Quick start

```python
from regulog_core import ComplianceVerifier, ClientProfile, PythonDatalogBackend, Fact, Rule

# Embedded verification, no LLM in the loop
verifier = ComplianceVerifier()
result = await verifier.verify(
    scenario="I want to invest £50,000 in Bitcoin",
    client_profile=ClientProfile(knowledge_score=2, is_retail=True),
    regulations=[...],   # supplied by you or a sibling package like regulog-search
)
print(result.compliant, result.violations, result.proof_id)
```

## What's in scope vs out of scope

**In scope (`regulog-core`):**
- `ComplianceVerifier`, `ClientProfile`, `ComplianceResult`
- `PythonDatalogBackend`, `Fact`, `Rule`, `DatalogProof`, `DerivationStep`
- Rule-pack content hashing, proof persistence, replay
- Entry-point discovery for installed rule packs

**Out of scope** — install the relevant sibling package:
- Retrieval / semantic search → `regulog-search`
- PDF ingestion + agent pipeline → `regulog-pipeline`
- Soufflé / Squirrel concrete engines → `regulog-runtime`
- LangChain / LangGraph / CrewAI / AutoGen / Claude SDK adapters → `regulog-integrations`
- Production HTTP service → `regulog-server`
- Unified CLI → `regulog-cli`
- The "kitchen sink" → `regulog`

## License

Dual-licensed under MIT or Apache 2.0 — your choice.
