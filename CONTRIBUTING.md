# Contributing to regulog

Thanks for your interest in regulog. This guide explains how to set up a
development environment, run the checks CI runs, and send a change.

By taking part you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).
Please report security issues privately as described in [SECURITY.md](SECURITY.md),
not in public issues.

## Before you start

regulog is experimental (see the Status section of the [README](README.md)). Bug
reports, test cases, documentation fixes and small, focused pull requests are the
most useful contributions. For larger changes, such as a new engine, a new
framework adapter or a change to the proof format, please open an issue first so we
can agree on the approach.

## Development environment

You need:

- Python 3.9 or newer
- [uv](https://docs.astral.sh/uv/)
- Optional: a stable Rust toolchain for the `regulog-core/` crate
- Optional: [Soufflé](https://souffle-lang.github.io/) and the Squirrel VM. Tests
  that need them skip when they are missing.

```bash
git clone https://github.com/esploro-group/regulog
cd regulog
uv sync --all-packages --all-extras
```

This installs every package under `packages/` in editable mode into `.venv/`.

## Repository layout

| Path | What lives there |
| --- | --- |
| `packages/<name>/src/<import_name>/` | Source for each Python package |
| `packages/<name>/tests/` | Tests for that package |
| `packages/<name>/CHANGELOG.md` | Per-package changelog |
| `regulog-core/` | Experimental Rust crate (not used by the Python packages) |
| `documentation/` | mkdocs site published at <https://docs.esploro.group/regulog/> |
| `docs/` | Design notes and worked examples |
| `examples/` | Sample regulations and notebooks |
| `.claude/skills/` | Claude Code skill definitions used by `RegulogAgentOptions` |

## Running the checks

CI runs the same commands as the Makefile:

```bash
make test-python   # pytest for each package
make test-rust     # cargo test -p regulog-core --no-default-features
make lint          # ruff check + cargo clippy -D warnings
make docs          # mkdocs build --strict
```

To work on one package:

```bash
uv run pytest packages/regulog-core/tests -v
uv run pytest packages/regulog-core/tests/test_backend.py -k derivation -v
```

Tests marked `integration` or `slow` can be selected with `-m`. Tests that need an
`OPENAI_API_KEY`, Soufflé, Squirrel or AutoGen skip themselves when those are not
available. No test should need network access or a paid API key to pass.

## Making a change

1. Fork the repository and create a branch from `main`.
2. Make your change, with tests. Bug fixes should include a test that fails
   without the fix.
3. Run `make lint` and the tests for the packages you touched.
4. If you changed user-facing behaviour, update the relevant docs page in
   `documentation/docs/` and add an entry under "Unreleased" in the package's
   `CHANGELOG.md`.
5. Open a pull request and fill in the template.

### Style

- Python: follow the ruff configuration in the root `pyproject.toml` (line length
  100). Add type hints to new public functions.
- Rust: `cargo fmt` and `cargo clippy -- -D warnings`.
- Keep packages independent. `regulog-core` must not depend on any other workspace
  member or on ML libraries.
- Write commit messages in the imperative mood ("Add X", "Fix Y"), with a short
  summary line and a body explaining why.

### Claims in docs and code

regulog is about evidence, so please keep descriptions accurate. Do not describe a
verdict as legally binding, "court-ready" or "certain". Say what was checked
against which rules, and point out anything that is heuristic, mocked or
incomplete.

## Licensing of contributions

regulog is dual-licensed under MIT or Apache-2.0. Unless you state otherwise, any
contribution you intentionally submit for inclusion is dual-licensed under the same
terms, with no additional terms or conditions.
