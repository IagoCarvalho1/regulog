# Changelog

All notable changes to this repository are recorded here. Each package under
`packages/` also keeps its own `CHANGELOG.md` with package-level detail.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
packages use [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Nothing
has been published to PyPI or crates.io yet.

## [Unreleased]

### Fixed (correctness and fail-open bugs)
- **The verifier fails closed** ([#1](https://github.com/esploro-group/regulog/issues/1)).
  `ComplianceVerifier` no longer releases a request it cannot vouch for: with no
  regulations, an unrecognised product, or a high-risk product with no rule specific
  to it (for example when retrieval missed the crypto rule), the verdict is
  `escalated` and `compliant` is `false`. `on_no_relevant_rule` chooses `escalate`
  (default), `block` or `allow` (the old behaviour). Results record
  `regulations_retrieved` and `regulations_considered`. The LangChain chain now passes
  the regulations it retrieved to the verifier, and the AutoGen and Claude Agent SDK
  default verifiers retrieve from their search tool.
- **`engines_consistent` no longer claims agreement when one engine ran**
  ([#4](https://github.com/esploro-group/regulog/issues/4)). It is `null`/`None`
  unless two or more engines ran; the new `engines_run` lists them. Server and CLI
  output updated.
- **`regulations_cited` lists only the regulations whose rule fired**
  ([#5](https://github.com/esploro-group/regulog/issues/5)). Every regulation
  evaluated is in `regulations_considered`, and each violation and derivation step
  carries `regulation_ids`.

- **`POST /v1/verify` with no rules is rejected with 422**
  ([#2](https://github.com/esploro-group/regulog/issues/2)), for `/v1/verify:batch`
  too, and an empty `rules: []` list counts as no rules. The kernel escalates an empty
  rule set instead of reporting it compliant. The server response now carries
  `verdict`, `regulations_considered`, `regulations_retrieved`, `escalation_required`,
  `escalation_reasons`, `derivation_steps`, `engines_run` and a nullable
  `engines_consistent`.

- **The audit-trail engine's Python fallback no longer returns a fixed verdict**
  ([#3](https://github.com/esploro-group/regulog/issues/3)). Without the Squirrel VM it
  refuses to evaluate: the `ExecutionTrace` is marked `evaluated=False` with no return
  value, `CombinedProof.is_consistent()` is `False` for it, `get_compliance_status()`
  raises, and `GeneratedComplianceProof.execute_with_engines` raises instead of
  reporting a two-engine verdict.

- **Server mtls mode no longer trusts any `X-Client-Cert` header**
  ([#6](https://github.com/esploro-group/regulog/issues/6)). The header is believed only
  from `mtls_trusted_proxies` (required; mtls refuses every request without it), with
  an optional shared proxy secret and certificate fingerprint pinning. The trust
  model is documented in `packages/regulog-server/README.md`.

### Added (verdict shape)
- `ComplianceResult` gains `verdict` (`released` | `blocked` | `escalated` |
  `refused`), `escalation_reasons`, `derivation_steps`, `audit_trail` and
  `to_dict()`, which emits the stable `regulog.verdict/v1` JSON shape used by
  `regulog verify --json`, the adapters and the server.

### Changed (breaking)
- **Renamed to regulog.** Distributions are now `regulog-*`,
  imports are `regulog_*`, the CLI is `regulog` and the server is
  `regulog-server`, the Rust crate is `regulog-core`, environment variables use the
  `REGULOG_` prefix, entry-point groups are `regulog.rule_packs` /
  `regulog.scenario_suites`, and proof IDs start `REGULOG-`.

### Added
- Finance examples: `examples/finance/promotion_gate.py` (block a non-compliant
  cryptoasset promotion before an AI adviser sends it) and
  `examples/finance/langgraph_adviser.py` (LangGraph adapter, no LLM needed).
- Logo, README screenshots and `scripts/screenshots/generate.py` to regenerate them.
- Community files for the public repository: `CODE_OF_CONDUCT.md` (Contributor
  Covenant 2.1), `SECURITY.md`, issue and pull request templates, and this file.
- Ruff configuration in the workspace root.
- CI jobs for the Rust crate (`cargo test`, `cargo clippy`) and for ruff.

### Changed
- README and docs site rewritten to describe the v0.3 package layout and to state
  plainly what is experimental: the keyword-driven demo verifier, the dual-engine
  path that needs an LLM, the prototype Rust crate, and that no package is on PyPI.
- Docs pages now use `regulog_*` import paths instead of the pre-0.3 `regulog.*` ones.
- Makefile targets now run the uv workspace and the Rust crate.

### Fixed
- `regulog-core` (Rust): test module compiles again; usearch insertion no longer
  segfaults (capacity is reserved before `add`).
- `regulog-pipeline`: four agents referenced `AgentResult` without importing it.
- `scripts/index_regulations.py` imports from `regulog_search`.
- `regulog-runtime` audit output no longer hard-codes `court_defensible`,
  `regulatory_examination_ready` and `mathematical_certainty` as true.

### Removed
- Healthcare examples and other material outside regulated finance.
- Scripts and docs that pointed at code that no longer exists.

## [0.3.0] - 2026-04-30

### Changed
- (As an internal prototype.) Split the monolithic package into a uv workspace of independently
  versioned packages: `regulog-core`, `regulog-search`, `regulog-runtime`, `regulog-llm`,
  `regulog-pipeline`, `regulog-integrations`, `regulog-cli`, `regulog-server` and the `regulog`
  meta-package. See each package's `CHANGELOG.md`.
