# Changelog

All notable changes to `regulog-search` are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versioning: [SemVer](https://semver.org/spec/v2.0.0.html).

## [0.3.0] — 2026-04-30

### Added
- Initial extraction from the monolithic `regulog` package as part of the v1.0 modular workspace rollout.
- `regulog_search.tool`: `ZVectorSearchTool`, `RegulationResult` — keyword-fallback aware retrieval tool.
- `regulog_search.zvector_engine`: `ZVectorRuleIndex` — sentence-transformer + zvec collection wrapper for semantic indexing.
- `regulog_search.predicate_signature`: `PredicateSignature`, `RegulationSignature`, `extract_predicate_signature_from_datalog`.
- `regulog_search.signature_index`: `PredicateSignatureIndex` with predicate and concept query APIs, JSON/pickle persistence, and merge support.
- `regulog_search.concept_extractor`: `ConceptExtractor`, `ExtractedConcepts` — regex-driven concept extraction with weighted predicate inference.
- `regulog_search.two_level`: `TwoLevelSemanticSearch`, `SearchResult` — combined predicate-signature + embedding retrieval pipeline.

### Notes
- Released alongside the workspace conversion. Imports inside this package now use `regulog_core` and `regulog_search`; the legacy `from regulog.tools.zvector_tool import …` and `from regulog.verification.predicate_signature import …` paths continue to work via the parent `regulog` distribution until v1.0.
