# Tools

> Retrieval primitives. The `ZVectorSearchTool` is the default search interface every adapter and the `ComplianceVerifier` use.

Source: [`regulog/tools/zvector_tool.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-search/src/regulog_search/tool.py).

---

## `RegulationResult`

The standard regulation type returned by every search call.

```python
@dataclass
class RegulationResult:
    id: str
    title: str
    text: str
    domain: str
    rule_type: str
    authority: str
    relevance_score: float
```

| Field | Meaning |
| --- | --- |
| `id` | Stable identifier (e.g. `"COBS_22_2_1R"`). Used as the citation in `ComplianceResult.regulations_cited`. |
| `title` | Short human-readable name. |
| `text` | Full regulation text. The compliance verifier inspects this string for trigger phrases. |
| `domain` | Coarse domain tag (for example `"financial_services"`). |
| `rule_type` | `"mandatory"`, `"principle"`, `"conduct"`, etc. |
| `authority` | Issuing body (`"FCA"`, `"SEC"`, `"HHS"`, …). |
| `relevance_score` | Normalised relevance in `[0, 1]`. From cosine similarity for zvec results, from word-overlap fraction for keyword fallback. |

---

## `ZVectorSearchTool`

Two-mode retrieval tool: zvec semantic search when an index is available, deterministic keyword fallback when it isn't.

```python
class ZVectorSearchTool:
    def __init__(self, index_path: Optional[str] = None) -> None: ...
```

### Loading regulations

```python
tool = ZVectorSearchTool()
tool.load_regulations([
    {"id": "COBS_22_2_1R", "title": "...", "text": "...",
     "domain": "financial_services", "rule_type": "mandatory", "authority": "FCA"},
])
```

`load_regulations()` populates the in-memory list used by the keyword fallback. It does **not** index into zvec — that requires running through the document pipeline ([`regulog-process`](cli-commands.md) / `DocumentSetProcessor`) or `scripts/index_regulations.py`.

### Searching

```python
results: List[RegulationResult] = await tool.search(
    query="cryptoasset risk warning",
    top_k=5,
    domain="financial_services",
)
```

| Argument | Default | Description |
| --- | --- | --- |
| `query` | — | Natural language query. |
| `top_k` | 5 | Maximum results returned. |
| `domain` | None | Optional domain filter. Applied at the keyword layer; zvec layer uses its own metadata index. |

### Search resolution order

1. **zvec layer** — try `ZVectorRuleIndex(path=self.index_path).search(...)`. If it raises, fall through to the keyword layer.
2. **Empty zvec result + loaded regulations** — fall through to the keyword layer (this prevents a silent "compliant" verdict when the zvec collection is empty but the user has explicitly loaded regulations).
3. **Keyword fallback** — score each loaded regulation by counting query words present in its title + text; sort and take top-k. Domain filter applied here. Returns empty if no regulations are loaded.

The fall-through behaviour is deterministic and exercised by every adapter integration test.

### Production indexing

To populate a zvec index from scratch:

```bash
python scripts/index_regulations.py \
    --input examples/data/fca_sample_regulations.json \
    --output ./regulog_regulations
```

Then point the tool at the path:

```python
tool = ZVectorSearchTool(index_path="./regulog_regulations")
results = await tool.search("cryptoasset risk warning", top_k=5)
```

The zvec layer uses `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dim) for embeddings and stores them in a `zvec.Collection`. See [Components → Two-Level Search](../components/two-level-search.md) for the index internals.

---

## Patterns

### Share one search tool across components

```python
search = ZVectorSearchTool(); search.load_regulations(regs)
verifier = ComplianceVerifier(search_tool=search)
retriever = RegulogRegulationRetriever(search_tool=search)
mcp = RegulogMcpServer(search_tool=search, verifier=verifier)
```

All three components hit the same index — no duplicate model loads, consistent results across adapters.

### Explicit regulation injection (skip search entirely)

`ComplianceVerifier.verify(scenario, profile, regulations=...)` accepts a pre-retrieved list:

```python
result = await verifier.verify(
    scenario=...,
    client_profile=...,
    regulations=[reg_dict_1, reg_dict_2, ...],   # bypasses search
)
```

This is the right pattern for tests where you want to control the rule set exactly.

---

## Reading next

- [Components → Two-Level Search](../components/two-level-search.md) — the predicate + embedding architecture.
- [Architecture → Predicate-Signature Index](../architecture/predicate-signature-index.md) — the rationale.
- [Reference → CLI Commands](cli-commands.md) — `regulog-process` for offline indexing.
