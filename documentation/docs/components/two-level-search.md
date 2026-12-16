# Two-Level Search

Hybrid semantic search combining predicate signatures and embeddings.

---

## Overview

regulog's two-level search provides efficient regulation retrieval:

- **Level 1**: Fast predicate signature matching (precision)
- **Level 2**: Embedding-based semantic search (recall)

```python
from regulog_search import (
    TwoLevelSemanticSearch,
    PredicateSignatureIndex,
    ConceptExtractor
)
```

---

## PredicateSignature

Represents a Datalog predicate with semantic information.

```python
from regulog_search import PredicateSignature

signature = PredicateSignature(
    predicate_name="client_knowledge",
    arity=3,
    type_signature=["ClientId", "ProductId", "Score"],
    source_regulation="COBS_10.2.1R",
    confidence=0.95,
    example_usage="client_knowledge(C, P, S) :- knowledge_test(C, P, S).",
    semantic_tags=["knowledge", "assessment", "suitability"]
)
```

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `predicate_name` | str | Predicate name |
| `arity` | int | Number of arguments |
| `type_signature` | List[str] | Argument type names |
| `source_regulation` | str | Source regulation reference |
| `confidence` | float | Extraction confidence |
| `example_usage` | str | Example Datalog usage |
| `semantic_tags` | List[str] | Semantic concept tags |

### Methods

```python
# Check if predicate matches a concept
score = signature.matches_concept("knowledge", concept_weight=0.8)
# Returns: similarity score

# Serialization
data = signature.to_dict()
restored = PredicateSignature.from_dict(data)
```

---

## RegulationSignature

Complete signature for a regulation.

```python
from regulog_search import RegulationSignature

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
```

### Methods

```python
# Get all predicate names
names = regulation.get_predicate_names()
# Returns: {"client_knowledge", "risk_appropriate", "can_recommend"}

# Get specific predicate
pred = regulation.get_predicate("client_knowledge")

# Match weighted concepts
matches = regulation.match_concepts(
    concepts={"knowledge": 0.9, "suitability": 0.7},
    threshold=0.6
)
```

---

## PredicateSignatureIndex

O(1) lookup index for concept-to-regulation matching.

```python
from regulog_search import PredicateSignatureIndex

index = PredicateSignatureIndex()

# Add regulations
index.add_regulation_signature(regulation1)
index.add_regulation_signature(regulation2)

# Query by concepts
results = index.query_by_concepts(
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
all_preds = index.get_all_predicate_names()
```

### Persistence

```python
# Save index
index.save("./cache/predicate_index.pkl")

# Load index
index = PredicateSignatureIndex()
index.load("./cache/predicate_index.pkl")
```

---

## ConceptExtractor

Extracts semantic concepts from natural language queries.

```python
from regulog_search import ConceptExtractor

extractor = ConceptExtractor()

concepts = extractor.extract(
    "Can I recommend cryptocurrency to elderly clients?"
)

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

### Methods

```python
# Extract with custom weights
concepts = extractor.extract(
    query="investment suitability requirements",
    entity_weight=0.8,
    action_weight=0.9,
    relation_weight=0.6
)

# Get weighted concepts only
weighted = extractor.get_weighted_concepts(query)
```

---

## TwoLevelSemanticSearch

Main search interface combining both levels.

### Constructor

```python
from regulog_search import TwoLevelSemanticSearch

search = TwoLevelSemanticSearch(
    signature_index=index,
    concept_extractor=extractor,
    embedding_retriever=embeddings  # Optional
)
```

### Search

```python
results = await search.search(
    query="Can I recommend structured products to retail clients?",
    top_k=5,
    level1_threshold=0.6,
    level2_enabled=True
)

for result in results:
    print(f"Regulation: {result.regulation_id}")
    print(f"Score: {result.overall_score:.2f}")
    print(f"L1: {result.predicate_match_score:.2f}")
    print(f"L2: {result.embedding_score:.2f}")
```

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `query` | str | Required | Natural language query |
| `top_k` | int | 10 | Number of results |
| `level1_threshold` | float | 0.5 | L1 matching threshold |
| `level2_enabled` | bool | True | Enable embedding search |

---

## SearchResult

Result from two-level search.

```python
@dataclass
class SearchResult:
    regulation_id: str
    document_id: str
    section_id: str
    page_number: int
    text_excerpt: str
    overall_score: float
    predicate_match_score: float
    embedding_score: float
    matched_predicates: List[str]
    provenance: Dict[str, Any]
```

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `regulation_id` | str | Matched regulation ID |
| `document_id` | str | Source document ID |
| `section_id` | str | Section identifier |
| `page_number` | int | Page number |
| `text_excerpt` | str | Relevant text snippet |
| `overall_score` | float | Combined score |
| `predicate_match_score` | float | Level 1 score |
| `embedding_score` | float | Level 2 score |
| `matched_predicates` | List[str] | Predicates that matched |
| `provenance` | dict | Source tracking info |

---

## Scoring

Combined score formula:

```python
overall_score = 0.4 * level1_score + 0.6 * level2_score
```

Adjust weights as needed:

```python
search = TwoLevelSemanticSearch(
    signature_index=index,
    concept_extractor=extractor,
    level1_weight=0.5,    # More weight on predicate matching
    level2_weight=0.5     # Equal weight on embeddings
)
```

---

## Explain Search

Get human-readable explanation of search results:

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
```

---

## Statistics

```python
stats = search.get_statistics()
print(f"Total searches: {stats['total_searches']}")
print(f"Avg L1 time: {stats['avg_level1_time_ms']}ms")
print(f"Avg L2 time: {stats['avg_level2_time_ms']}ms")
print(f"Cache hit rate: {stats['cache_hit_rate']:.0%}")
```

---

## Performance Tips

### 1. Pre-filter with Level 1 Only

```python
# Fast L1-only search
results = await search.search(
    query=query,
    level2_enabled=False,
    level1_threshold=0.5
)
```

### 2. Cache the Index

```python
# Load once, reuse
index.load("./cache/index.pkl")
search = TwoLevelSemanticSearch(index, extractor)

# Multiple queries use cached index
for q in queries:
    results = await search.search(q)
```

### 3. Adjust Thresholds

```python
# Stricter threshold = fewer candidates = faster
results = await search.search(
    query=query,
    level1_threshold=0.7,  # Higher = faster
    top_k=5
)
```
