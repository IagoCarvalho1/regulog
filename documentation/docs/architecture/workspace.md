# Workspace structure

> Nine distributions in one repo, designed to be released and depended on independently. None are published to PyPI yet: install from a source checkout with `uv sync --all-packages`.

This page documents the modular workspace layout (v0.3.0 onwards). Every distribution is a fully-formed PEP 621 project with its own `pyproject.toml`, `README.md`, `CHANGELOG.md`, and tests. The `uv` workspace at the repo root coordinates them.

## Distribution map

| Package | Importable | Wheel size | What it owns |
| --- | --- | ---: | --- |
| `regulog-core` | `regulog_core` | **15 KB** | Verification kernel: `ComplianceVerifier`, `PythonDatalogBackend`, types, provenance, registry. |
| `regulog-search` | `regulog_search` | 18 KB | Retrieval (`ZVectorSearchTool`, predicate signatures, two-level search). |
| `regulog-runtime` | `regulog_runtime` | 27 KB | Dual-engine reasoning: `ExecutionEngine` ABC + Soufflé / Squirrel / Python concrete backends. |
| `regulog-llm` | `regulog_llm` | 14 KB | Provider adapters (OpenAI, Ollama). |
| `regulog-pipeline` | `regulog_pipeline` | 56 KB | PDF → rules: agents, squirrel objects, document coordinator. |
| `regulog-integrations` | `regulog_integrations` | 15 KB | LangChain / LangGraph / CrewAI / AutoGen / Claude SDK adapters. |
| `regulog-cli` | `regulog_cli` (`regulog`) | 30 KB | Unified CLI binary (`verify`, `process`, `quality`, `index`, `rules`, `replay`, `scenarios`, `regimes`, `init`, `doctor`, `version`). |
| `regulog-server` | `regulog_server` (`regulog-server`) | 29 KB | FastAPI request-path service. |
| `regulog` (meta) | `regulog` | 3 KB | Empty meta-package that depends on every member. |

## Installation tiers

```bash
# From a source checkout (packages are not on PyPI yet)

# Tier 1 — embed the kernel only (request-path verifier, no ML deps)
pip install -e packages/regulog-core

# Tier 2 — CLI (plus any domain pack you have installed)
pip install -e packages/regulog-core -e packages/regulog-cli
regulog rules list

# Tier 3 — HTTP service
pip install -e packages/regulog-core -e packages/regulog-search -e packages/regulog-server
regulog-server                                     # uvicorn binding 0.0.0.0:8080

# Tier 4 — everything
uv sync --all-packages
```

## Dependency graph

```mermaid
graph TD
    Core[regulog-core]
    Search[regulog-search]
    Runtime[regulog-runtime]
    LLM[regulog-llm]
    Pipeline[regulog-pipeline]
    Integrations[regulog-integrations]
    CLI[regulog-cli]
    Server[regulog-server]
    Meta[regulog]

    Search --> Core
    Runtime --> Core
    LLM --> Core
    LLM --> Runtime
    Pipeline --> Core
    Pipeline --> Search
    Integrations --> Core
    Integrations --> Search
    CLI --> Core
    Server --> Core
    Server --> Search
    Meta --> CLI
    Meta --> Server
    Meta --> Search
    Meta --> Pipeline
    Meta --> Integrations
    Meta --> Runtime
    Meta --> LLM
```

Three properties to read off this graph:

1. **`regulog-core` has no upstream dependencies.** It is the kernel — embeddable in any service, CI-friendly, sub-second cold-start, no GPU concerns.
2. **`regulog-cli` runs degraded gracefully if optional packages aren't installed.** `regulog verify` works with `regulog-core` alone. `regulog process <pdf>` requires `regulog-pipeline`; the CLI detects missing capabilities and prints actionable install hints.
3. **`regulog-server` does not depend on `regulog-pipeline` or `regulog-llm`.** The request path is deterministic — verification only. PDF ingestion and LLM proof generation are batch / offline jobs.

## Domain packs

A *domain pack* is a third-party distribution that registers itself with the regulog toolkit via two entry-point groups:

| Group | What it advertises |
| --- | --- |
| `regulog.rule_packs` | A factory function returning a rule-pack dict (id, version, regulations, verifier class, scenarios, digests). |
| `regulog.scenario_suites` | A factory function returning an iterable of named scenarios. |

Once installed, the regulog CLI auto-discovers them:

```bash
$ pip install my-regulog-pack        # any distribution declaring the entry points
$ regulog rules list
example/my-pack

$ regulog scenarios run --suite my-pack
```

No domain packs ship in this repository. A pack lives in its own repository and depends only on `regulog-core`.

## Workspace tooling

The repo root `pyproject.toml` is a pure `uv` workspace declaration:

```toml
[tool.uv.workspace]
members = ["packages/*"]

[tool.uv.sources]
regulog-core = { workspace = true }
# ... one entry per member
```

`uv sync --all-packages` installs every member in editable mode. CI runs the per-package test matrix in parallel (10 packages × 3 Python versions). Each package is released independently with a tag of the form `<package>-v<semver>`, e.g. `regulog-core-v0.3.0`. PyPI publishing uses trusted-publisher OIDC.

## Reading next

- [Architecture → Overview](overview.md)
- [Architecture → Dual-Engine](dual-engine.md)
- [Architecture → Extending regulog](extending-regulog.md) — how to add a fourth jurisdiction or a new framework adapter.
