# Semantic Search

regulog's two-level semantic search for efficient regulation retrieval.

---

## Overview

regulog uses a hybrid approach combining predicate signatures and embeddings for optimal precision and recall.

```mermaid
graph TB
    A[Query] --> B[Concept Extraction]
    B --> C[Level 1: Predicate Matching]
    C --> D[Candidate Regulations]
    D --> E[Level 2: Embedding Search]
    E --> F[Ranked Results]
```

---

## Two-Level Architecture

### Level 1: Predicate Signature Matching

Fast, coarse filtering using predicate signatures:

- Extracts concepts from natural language queries
- Matches to predicate signatures in regulations
- Filters thousands of regulations to ~10 candidates
- **High precision**, fast execution

### Level 2: Embedding Retrieval

Fine-grained search within Level 1 candidates:

- Uses embeddings for semantic similarity
- Finds specific sections and pages
- **High recall** within filtered candidates

### Combined Scoring

```python
final_score = 0.4 * level1_score + 0.6 * level2_score
```

---

## Basic Usage

```python
from regulog import RegulogEngine

engine = RegulogEngine()
await engine.initialize()
await engine.load_rule_set("./rules/fca_suitability.srf")

# Search for relevant regulations
results = await engine.similarity_search(
    query_text="Can I recommend cryptocurrency to elderly clients?",
    rule_set_path="./rules/fca_suitability.srf",
    k=10
)

for result in results:
    print(f"Regulation: {result['regulation_id']}")
    print(f"Score: {result['score']:.2f}")
    print(f"Section: {result['section_id']}")
    print(f"Excerpt: {result['text_excerpt'][:100]}...")
```

---

## Predicate Signatures

### What is a Predicate Signature?

A predicate signature captures the semantic meaning of a Datalog predicate:

```python
from regulog_search import PredicateSignature

signature = PredicateSignature(
    predicate_name="client_knowledge",
    arity=3,
    type_signature=["ClientId", "ProductId", "Score"],
    source_regulation="COBS_10.2.1R",
    confidence=0.95,
    semantic_tags=["knowledge", "assessment", "suitability"]
)
```

### Extracting Signatures from Datalog

```python
from regulog_search import extract_predicate_signature_from_datalog

datalog_text = """
suitable_investment(ClientId, ProductId) :-
    client_knowledge(ClientId, ProductId, Score),
    Score >= 4.
"""

signatures = extract_predicate_signature_from_datalog(datalog_text)
# Returns signatures for both predicates
```

---

## Concept Extraction

The ConceptExtractor identifies key concepts from queries:

```python
from regulog_search import ConceptExtractor

extractor = ConceptExtractor()
concepts = extractor.extract("Can I recommend crypto to elderly client?")

# Result:
# {
#     "entities": ["cryptocurrency", "client", "elderly"],
#     "actions": ["recommend"],
#     "relations": ["suitability", "age-related"],
#     "weighted_concepts": {
#         "recommend": 0.9,
#         "cryptocurrency": 0.85,
#         "client": 0.7,
#         "elderly": 0.6
#     }
# }
```

---

## Two-Level Search

### Using TwoLevelSemanticSearch

```python
from regulog_search import (
    TwoLevelSemanticSearch,
    PredicateSignatureIndex,
    ConceptExtractor
)

# Build the search system
index = PredicateSignatureIndex()
index.add_regulation_signature(regulation1)
index.add_regulation_signature(regulation2)

extractor = ConceptExtractor()
search = TwoLevelSemanticSearch(
    signature_index=index,
    concept_extractor=extractor,
    embedding_retriever=embeddings  # Optional
)

# Search
results = await search.search(
    query="Can I recommend structured products to retail clients?",
    top_k=5,
    level1_threshold=0.6,
    level2_enabled=True
)

for result in results:
    print(f"Regulation: {result.regulation_id}")
    print(f"Overall Score: {result.overall_score:.2f}")
    print(f"L1 Score: {result.predicate_match_score:.2f}")
    print(f"L2 Score: {result.embedding_score:.2f}")
    print(f"Matched Predicates: {result.matched_predicates}")
```

### Search Result Structure

| Field | Description |
|-------|-------------|
| `regulation_id` | Matched regulation identifier |
| `document_id` | Source document |
| `section_id` | Specific section |
| `page_number` | Page in source document |
| `text_excerpt` | Relevant text snippet |
| `overall_score` | Combined L1+L2 score |
| `predicate_match_score` | Level 1 score |
| `embedding_score` | Level 2 score |
| `matched_predicates` | Which predicates matched |
| `provenance` | Source tracking info |

---

## Explaining Search Results

```python
explanation = search.explain_search(query, result)
print(explanation)
```

Output:
```
Search Explanation for: "Can I recommend crypto to elderly client?"

Level 1 (Predicate Matching):
  Query concepts: [recommend, cryptocurrency, client, elderly]
  Matched predicates: [can_recommend, client_knowledge, age_appropriate]
  L1 Score: 0.78

Level 2 (Embedding Similarity):
  Matched section: COBS 10.2.1R - Suitability Assessment
  Semantic similarity: 0.82
  L2 Score: 0.82

Combined Score: 0.80
Reason: High match on suitability predicates + semantic similarity to
        client knowledge requirements.
```

---

## Building the Index

### Adding Regulations

```python
from regulog_search import (
    PredicateSignatureIndex,
    RegulationSignature,
    PredicateSignature
)

index = PredicateSignatureIndex()

# Add regulation with its predicates
regulation = RegulationSignature(
    regulation_id="COBS_10.2",
    predicates=[
        PredicateSignature("client_knowledge", 3, [...]),
        PredicateSignature("risk_appropriate", 2, [...]),
        PredicateSignature("can_recommend", 3, [...])
    ],
    document_source="fca_cobs_chapter_10.pdf",
    metadata={"effective_date": "2024-01-01"}
)

index.add_regulation_signature(regulation)
```

### Querying the Index

```python
# Query by concepts
matches = index.query_by_concepts(
    weighted_concepts={
        "recommend": 0.9,
        "knowledge": 0.8,
        "suitability": 0.7
    },
    threshold=0.6,
    top_k=10
)

# Get specific regulation
sig = index.get_signature("COBS_10.2")

# Get all predicate names
all_predicates = index.get_all_predicate_names()
```

---

## Configuration

```python
from regulog import RegulogConfig

config = RegulogConfig(
    # Vector search settings
    embedding_dimension=384,
    vector_connectivity=16,
    max_search_results=100,
    search_timeout_ms=5,

    # Quality thresholds
    min_precision_at_5=0.80,
    min_recall_at_10=0.70
)

engine = RegulogEngine(config)
```

---

## Performance Tips

### 1. Pre-filter with Level 1

Level 1 is much faster than embedding search:

```python
# Fast L1-only search for initial filtering
results = await search.search(
    query=query,
    level2_enabled=False,  # Skip embeddings
    level1_threshold=0.5
)
```

### 2. Tune Thresholds

```python
# Stricter L1 threshold = fewer L2 candidates = faster
results = await search.search(
    query=query,
    level1_threshold=0.7,  # Higher = fewer candidates
    top_k=5
)
```

### 3. Cache Index

```python
# Load index once, reuse for multiple queries
index = PredicateSignatureIndex()
index.load("./cache/predicate_index.pkl")

# Multiple queries use same index
for query in queries:
    results = await search.search(query)
```

---

## Next Steps

- [Two-Level Search API](../components/two-level-search.md) - Full API reference
- [Compliance Verification](compliance-verification.md) - Using search with verification
