# regulog-search

> Two-level semantic search for [regulog](https://github.com/esploro-group/regulog). Predicate-signature filtering plus embedding-based fine-grained retrieval over regulations.

`regulog-search` is the retrieval layer of the regulog toolkit. It turns natural-language queries into the right slice of regulatory text by combining two complementary strategies:

1. **Level 1 — predicate-signature matching.** The `LogicSynthesizerAgent` produces a `RegulationSignature` per rule pack (predicate names, arities, type signatures, semantic tags). At query time the `ConceptExtractor` pulls concepts out of the user's question and the `PredicateSignatureIndex` filters thousands of regulations down to ~10 high-precision candidates.
2. **Level 2 — embedding retrieval.** Within those candidates, `ZVectorRuleIndex` runs sentence-transformer embeddings through a [zvec](https://pypi.org/project/zvec/) collection to surface the specific section that answers the query.

Use this package when you need *retrieval*. If you only need to verify a pre-loaded set of regulations, install [`regulog-core`](../regulog-core/) on its own — `regulog-search` depends on it for the verification primitives but adds the heavyweight ML stack on top.

## Install

> **Not yet on PyPI.** Install from a source checkout: `uv sync --all-packages`
> at the repo root, or `pip install -e packages/regulog-search`. The `pip install` lines
> below show the intended package and extras names.

```bash
pip install regulog-search
```

This pulls in `sentence-transformers`, `torch`, `zvec`, `spacy`, and friends. If you want a slimmer install, depend on `regulog-core` directly.

## Quick start

```python
import asyncio
from regulog_search import (
    ZVectorSearchTool,
    PredicateSignatureIndex,
    ConceptExtractor,
    TwoLevelSemanticSearch,
)

async def main() -> None:
    # Simple zvec-backed search with keyword fallback
    tool = ZVectorSearchTool(index_path="./regulog_regulations")
    tool.load_regulations([
        {"id": "COBS_9.2.1R", "title": "Suitability", "text": "Firms must assess client knowledge...",
         "domain": "fca", "rule_type": "conduct", "authority": "FCA"},
    ])
    results = await tool.search("client knowledge requirements", top_k=3)
    for r in results:
        print(r.id, r.relevance_score)

asyncio.run(main())
```

For the two-level pipeline (predicate-signature matching + embeddings), build a `PredicateSignatureIndex`, point a `TwoLevelSemanticSearch` at it together with a `ConceptExtractor` and an embedding retriever, then call `await search.search(query)`.

## What's in scope vs out of scope

**In scope (`regulog-search`):**
- `ZVectorSearchTool`, `RegulationResult` — the embedded search tool with keyword fallback.
- `ZVectorRuleIndex` — sentence-transformer + zvec collection wrapper.
- `PredicateSignature`, `RegulationSignature`, `extract_predicate_signature_from_datalog`.
- `PredicateSignatureIndex` — inverted index with concept/predicate query APIs.
- `ConceptExtractor`, `ExtractedConcepts`.
- `TwoLevelSemanticSearch`, `SearchResult`.

**Out of scope** — install the relevant sibling package:
- Verification kernel (`ComplianceVerifier`, proof types) → [`regulog-core`](../regulog-core/)
- Soufflé / Squirrel concrete engines → `regulog-runtime`
- LLM-driven rule synthesis → `regulog-llm`
- PDF ingestion + agent pipeline → `regulog-pipeline`
- LangChain / LangGraph / CrewAI / AutoGen / Claude SDK adapters → `regulog-integrations`
- Production HTTP service → `regulog-server`
- Unified CLI → `regulog-cli`

## License

Dual-licensed under MIT or Apache 2.0 — your choice.
