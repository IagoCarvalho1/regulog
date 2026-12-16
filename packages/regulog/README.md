# regulog — full toolkit installer

`regulog` is the **kitchen-sink meta-package** for the regulog toolkit (Squirrel
Compliance Reasoning and Analysis Toolkit). Installing it pulls in every
workspace member as a runtime dependency.

This distribution is **deliberately empty** — it ships no Python code beyond a
version string. Its only job is to declare the umbrella dependency set.

> **Not on PyPI yet.** None of the regulog packages are published, so
> `pip install regulog` does not work yet. Install from source instead:
>
> ```bash
> git clone https://github.com/esploro-group/regulog && cd regulog
> uv sync --all-packages
> ```
>
> The `pip install` commands below describe the intended per-package layout
> and work against a local checkout (`pip install -e packages/<name>`).

## Install matrix

Pick the tier that matches your deployment.

| Tier              | Command                                       | What you get                                            |
| ----------------- | --------------------------------------------- | ------------------------------------------------------- |
| **Kernel**        | `pip install regulog-core`                      | Pure-Python verification kernel (~5 MB, no ML deps).    |
| **CLI**           | `pip install regulog-cli`                       | Typer CLI plus the verification kernel.                 |
| **Kitchen sink**  | `uv sync --all-packages` (from source)                         | Every workspace member: core, search, runtime, LLM,     |
|                   |                                               | pipeline, integrations, CLI, server.                    |

For embedding-friendly workloads, prefer the kernel tier. For production
services, prefer the explicit set you actually need; this meta-package is the
convenience option for development environments and demos.

## Workspace members

Each member ships independently and has its own README and CHANGELOG.

- [`regulog-core`](../regulog-core/README.md) — verification kernel, Datalog backend, proof types.
- [`regulog-search`](../regulog-search/README.md) — regulation retrieval and embedding adapters.
- [`regulog-runtime`](../regulog-runtime/README.md) — agent orchestration runtime.
- [`regulog-llm`](../regulog-llm/README.md) — LLM provider adapters.
- [`regulog-pipeline`](../regulog-pipeline/README.md) — end-to-end compliance pipelines.
- [`regulog-integrations`](../regulog-integrations/README.md) — third-party framework adapters (LangChain, LangGraph, AutoGen, CrewAI, Claude SDK).
- [`regulog-cli`](../regulog-cli/README.md) — unified Typer command-line interface.
- [`regulog-server`](../regulog-server/README.md) — production HTTP service.

## No re-exports

Importing from the meta-package itself does not give you anything useful:

```python
import regulog
regulog.__version__       # "0.3.0"
regulog.ComplianceVerifier  # AttributeError — by design
```

Always import from the concrete sub-package:

```python
from regulog_core import ComplianceVerifier, ClientProfile
from regulog_cli.app import main
from regulog_server.app import create_app
```

This keeps the dependency graph explicit and lets downstream projects depend on
exactly what they use.

## More

- Main repo: [`esploro-group/regulog`](https://github.com/esploro-group/regulog)
- Documentation: <https://esploro-group.github.io/regulog/>

## License

MIT OR Apache-2.0.
