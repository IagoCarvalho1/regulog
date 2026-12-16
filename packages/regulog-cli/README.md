# regulog-cli

Unified Typer-based command-line interface for the regulog compliance toolkit.

The `regulog` console script replaces the legacy `regulog-process`/`regulog-verify`/`regulog-quality`
trio with a single nested-command binary built on Typer + Rich + Pydantic-Settings.

## Install

> **Not yet on PyPI.** Install from a source checkout: `uv sync --all-packages`
> at the repo root, or `pip install -e packages/regulog-cli`. The `pip install` lines
> below show the intended package and extras names.

```bash
pip install regulog-cli           # core only — verify, replay, rules, doctor
pip install "regulog-cli[search]" # add zvec semantic indexing
pip install "regulog-cli[all]"    # all workspace members
```

## Quickstart

```bash
regulog --help
regulog doctor
regulog version
regulog verify --client '{"knowledge_score": 1, "is_retail": true}' \
             --scenario "I want to invest £50,000 in Bitcoin" \
             --rules-file regulations.json
regulog init my-compliance-project
```

## Subcommands

| Command | Capability gate | Description |
| --- | --- | --- |
| `regulog verify` | `regulog-core` | Run a one-shot verification. |
| `regulog process` | `regulog-pipeline` | Process a regulatory PDF into rules. |
| `regulog quality` | `regulog-pipeline` | Score a rule set against quality metrics. |
| `regulog index` | `regulog-search` | Build a zvec semantic index from a regulation corpus. |
| `regulog rules` | `regulog-core` | Pack / sign / verify / show / list rule packs. |
| `regulog replay` | `regulog-core` | Re-run a stored proof and report whether it reproduces. |
| `regulog scenarios` | `regulog-core` | List and run scenario suites. |
| `regulog regimes` | `regulog-core` | Inspect installed regulatory regimes. |
| `regulog init` | `regulog-core` | Scaffold a new project. |
| `regulog doctor` | `regulog-core` | Health check for installed components. |
| `regulog version` | `regulog-core` | Print version + provenance. |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success / verdict compliant. |
| `1` | Verdict non-compliant. |
| `2` | Invalid input / argument / config. |
| `3` | Optional capability missing — install hint printed to stderr. |

## License

Dual-licensed under MIT or Apache-2.0.
