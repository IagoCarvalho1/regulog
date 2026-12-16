<p align="center">
  <img src="documentation/docs/assets/logo.svg" width="260" alt="regulog" />
</p>

<h3 align="center">Compliance checks inside your finance AI agents.</h3>

<p align="center">
  Put a rule check between an AI adviser, trading agent or onboarding bot and the customer.
  A non-compliant action is blocked before it happens, with the rule it broke and a trail
  your compliance team can replay.
</p>

<p align="center">
  <a href="https://github.com/esploro-group/regulog/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/esploro-group/regulog/actions/workflows/ci.yml/badge.svg"></a>
  <a href="#license"><img alt="License: MIT or Apache-2.0" src="https://img.shields.io/badge/license-MIT%20%7C%20Apache--2.0-14324f.svg"></a>
  <a href="pyproject.toml"><img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-14324f.svg"></a>
  <a href="https://docs.esploro.group/regulog/"><img alt="Docs: docs.esploro.group/regulog" src="https://img.shields.io/badge/docs-docs.esploro.group%2Fregulog-14324f.svg"></a>
  <a href="#status"><img alt="Status: experimental" src="https://img.shields.io/badge/status-experimental-b79b52.svg"></a>
</p>

regulog is the **agent integration layer** for regulated-finance compliance. It gives a fintech
team three things:

- **Drop-in adapters** for LangChain, LangGraph, CrewAI, AutoGen and the Claude Agent SDK, so an
  adviser, trading or onboarding agent checks an action before it takes it.
- **A dual-engine runtime.** Rules are written as Datalog, so every verdict comes with a
  derivation: which rule fired on which facts. A second, human-readable audit trail is produced
  alongside it, and the two have to agree before an action is released.
- **The plumbing around it:** a PDF-to-rules ingestion pipeline, regulation retrieval, a
  `regulog` CLI with replayable proof records, and a FastAPI server (`regulog-server`).

Formerly an internal prototype. Part of [Esploro](https://www.esploro.group), a group of evidence-first,
open-source finance tools.

> **Need certified rule packs rather than an agent runtime?** Look at
> **[carveout](https://github.com/esploro-group/carveout)**, the Esploro project focused on
> regulation accuracy. regulog's own example rules are illustrative paraphrases, not
> verbatim regulatory text.

![An AI adviser's draft retail promotion for Bitcoin, offering a £50 bonus and no risk warning, is blocked before sending. The table cites two rules, FCA-COBS-4.12A/no-incentives and FCA-COBS-4.12A/risk-warning. Below it, the Datalog derivation shows both violations derived for draft D-101, the audit trail answers four checklist questions, and both engines agree. A second draft carrying the prescribed risk warning is released. Each verdict is written to a proof record with a rule-pack SHA-256.](documentation/docs/assets/screenshots/promotion-gate.png)

<sub>A real run of <a href="examples/finance/promotion_gate.py"><code>examples/finance/promotion_gate.py</code></a>.
The two FCA rules are illustrative paraphrases of COBS 4.12A and the facts are pulled from the
draft with a keyword heuristic. The example shows the gate pattern; it is not a reviewed rule set.</sub>

---

## What you can build with it

| Job | How regulog fits |
| --- | --- |
| **An AI adviser or chat agent must not send a non-compliant financial promotion** (FCA, MiCA, SEC) | Check each draft before it is sent. Block it with the cited rule, or release it ([example](examples/finance/promotion_gate.py)). |
| **A suitability or appropriateness check before an agent recommends a product** | Wrap the recommendation step of your LangGraph or CrewAI workflow with the verifier ([example](examples/finance/langgraph_adviser.py)). |
| **Pre-checks on a trading or treasury agent's orders and tool calls** | Expose the verifier as an MCP or framework tool that the agent must call first, or call `regulog-server` from your order path. |
| **KYC/AML onboarding rules in a customer onboarding flow** | Encode the rules as Datalog over the onboarding facts and run them per applicant. |
| **An auditable trail for compliance teams and supervisors** | Every verdict can be persisted as a proof record (inputs, verdict, derivation, rule-pack hash) and replayed later with `regulog replay`. |

The first two rows have runnable examples. The trading and KYC/AML rows describe how you would
wire regulog in; there is no ready-made rule pack for them yet.

---

## How it works

```mermaid
flowchart LR
    A["Finance agent<br/>(adviser, trading, onboarding)"] -->|"proposed action:<br/>promotion, order, recommendation"| B["regulog adapter<br/>LangChain · LangGraph · CrewAI<br/>AutoGen · Claude Agent SDK"]
    B --> R["Retrieve relevant rules<br/>(regulog-search)"]
    R --> D["Datalog engine<br/>derivation tree"]
    R --> S["Audit-trail engine<br/>human-readable trace"]
    D --> C{"Engines agree?"}
    S --> C
    C -->|"yes, no violation"| OK["Release action"]
    C -->|"yes, violation"| NO["Block, with cited rule"]
    C -->|"no"| REF["Refuse, flag disagreement"]
    OK --> P[("Proof record<br/>inputs, verdict, derivation,<br/>rule-pack SHA-256")]
    NO --> P
    REF --> P
```

Rules can be written by hand, or produced from regulatory PDFs by the `regulog-pipeline` agents
(extract, aggregate, resolve conflicts, synthesise Datalog). Either way you should review them.

### In a LangGraph workflow

![A LangGraph adviser workflow with three nodes: regulation_search, compliance_verify, response_format. A retail client with knowledge score 2 asks the agent to put £50,000 of savings into Bitcoin. Ten sample FCA rules are checked, the request is BLOCKED with violation_crypto, and the agent replies "I cannot recommend this investment" with a proof ID. A second client asking for a £15,000 equity index fund is RELEASED.](documentation/docs/assets/screenshots/langgraph-adviser.png)

<sub>A real run of <a href="examples/finance/langgraph_adviser.py"><code>examples/finance/langgraph_adviser.py</code></a>,
no LLM or API key. It uses the built-in demo verifier and the sample rules in
<code>examples/data/</code>, and checks every rule rather than the top five retrieved ones (see
<a href="#status">Status</a> for why).</sub>

### As an HTTP service

<p>
  <img src="documentation/docs/assets/screenshots/server-verify.png" width="49%" alt="JSON response from POST /v1/verify on a local regulog-server for a retail Bitcoin scenario: compliant false, one violation (violation_crypto), regulations_cited COBS_10_2_1R and COBS_22_2_1R, a REGULOG proof ID, and engines_consistent true." />
  <img src="documentation/docs/assets/screenshots/server-openapi.png" width="49%" alt="The FastAPI docs page of regulog-server 0.3.0, listing endpoints for verify and verify:batch, fetching and replaying stored proofs, listing and inspecting rule packs, regimes, and health and readiness probes." />
</p>

<sub>A local <code>regulog-server</code>: a verify call, and the generated API docs at <code>/docs</code>.</sub>

---

## Quickstart

None of the packages are on PyPI yet, so install from source. You need Python 3.9+ and
[uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/esploro-group/regulog
cd regulog
uv sync --all-packages --all-extras

uv run python examples/finance/promotion_gate.py     # the promotion gate above
uv run python examples/finance/langgraph_adviser.py  # the LangGraph workflow
```

From the command line:

```bash
uv run regulog verify \
  --client '{"knowledge_score": 2, "is_retail": true}' \
  --scenario 'Put £50,000 of my savings into Bitcoin' \
  --rules-file examples/data/fca_sample_regulations.json \
  --persist ./proofs
uv run regulog replay --help
uv run regulog-server --port 8080        # then open http://localhost:8080/docs
```

Writing your own rule in Python:

```python
from regulog_core import Fact, PythonDatalogBackend, Rule

backend = PythonDatalogBackend()
backend.add_facts([
    Fact("promotes", ("D-101", "cryptoasset")),
    Fact("audience", ("D-101", "retail")),
    Fact("risk_warning", ("D-101", "absent")),
])
backend.add_rule(Rule(
    head=Fact("violation_missing_risk_warning", ("P",)),
    body=[Fact("promotes", ("P", "cryptoasset")),
          Fact("audience", ("P", "retail")),
          Fact("risk_warning", ("P", "absent"))],
    source="FCA-COBS-4.12A/risk-warning",
))
proof = backend.run()
print(proof.violations)        # [{'predicate': 'violation_missing_risk_warning', 'args': ['D-101'], ...}]
print(proof.derivation_steps)  # the rule that fired and its substitution {'P': 'D-101'}
```

---

## Framework adapters

| Framework | Install extra | Entry points |
| --- | --- | --- |
| LangChain | `regulog-integrations[langchain]` | `RegulogComplianceTool`, `RegulogRegulationRetriever` |
| LangGraph | `regulog-integrations[langgraph]` | `build_compliance_graph()`, `ComplianceGraphBuilder` |
| CrewAI | `regulog-integrations[crewai]` | `ComplianceCrew`, `ComplianceAgent` |
| AutoGen | `regulog-integrations[autogen]` | `register_compliance_tools()` |
| Claude Agent SDK | `regulog-integrations[claude]` | `RegulogMcpServer`, `RegulogAgentOptions` |

All adapters wrap the same verifier, so the notes under [Status](#status) apply to each of them.
Per-framework guides are in the [integrations docs](https://docs.esploro.group/regulog/integrations/).

---

## Status

regulog is **experimental (v0.3)**. Please read this before relying on it.

- **A verdict is only as good as its rules and facts.** A Datalog derivation is deterministic and
  inspectable *relative to the encoded rules and the facts you supply*. It does not show that the
  rules capture the regulation correctly, or that the facts were extracted correctly. Nothing here
  is legal advice. No rule set in this repository has been reviewed by a regulator or a compliance
  professional, and the sample regulations in `examples/data/` are short paraphrases whose IDs have
  not been checked against the FCA Handbook.
- **The built-in `ComplianceVerifier` is a demo.** It derives rules from regulation text with
  keyword triggers (text mentioning "crypto" adds a retail/high-risk rule) and pulls facts from the
  scenario with regexes. `regulations_cited` lists every regulation considered, not only those that
  fired. The framework adapters use this verifier by default.
- **It fails open when retrieval misses a rule.** The verifier only checks the regulations it is
  given. With the default `ZVectorSearchTool` (top 5), the LangGraph example's Bitcoin request is
  released because the crypto rule is not retrieved. For a small rule pack, check every rule. Tracked in [#1](https://github.com/esploro-group/regulog/issues/1); a request with no rules at all is also reported compliant ([#2](https://github.com/esploro-group/regulog/issues/2)).
- **Dual-engine agreement needs the full runtime.** The agreement check
  (`CombinedProof.is_consistent`) lives in `regulog-runtime`'s `ComplianceEngine`, which uses an LLM
  to generate the Datalog and audit programs and needs Soufflé and the Squirrel VM to run them.
  Without the Squirrel VM, the audit engine's Python fallback is a fixed placeholder that does not
  evaluate the generated code ([#3](https://github.com/esploro-group/regulog/issues/3)). The plain `ComplianceVerifier` runs one engine and always reports
  `engines_consistent=true` ([#4](https://github.com/esploro-group/regulog/issues/4)). The promotion-gate example implements both encodings itself.
- **The server has no authentication by default** (`auth_mode=none`). Run it behind your own
  authenticating proxy. See [#6](https://github.com/esploro-group/regulog/issues/6), [#15](https://github.com/esploro-group/regulog/issues/15) and [#46](https://github.com/esploro-group/regulog/issues/46).
- **The AutoGen adapter does not currently import:** the extra resolves to `pyautogen` 0.10, which
  has no `autogen` module, so its tests skip ([#22](https://github.com/esploro-group/regulog/issues/22)).
- **The Rust crate (`regulog-core/`) is a prototype.** Similarity search is a placeholder, SRF
  read-back has a known header-size bug ([#9](https://github.com/esploro-group/regulog/issues/9)), and the PyO3 bindings do not compile ([#43](https://github.com/esploro-group/regulog/issues/43)). The
  Python packages do not use it.

---

## Repository layout

| Package | Import | What it contains |
| --- | --- | --- |
| [`regulog-core`](packages/regulog-core/) | `regulog_core` | `PythonDatalogBackend`, `ComplianceVerifier`, proof types, proof records and replay, rule-pack registry. Depends only on `pydantic` and `structlog`. |
| [`regulog-search`](packages/regulog-search/) | `regulog_search` | Regulation retrieval: predicate signatures, two-level search, `ZVectorSearchTool` |
| [`regulog-runtime`](packages/regulog-runtime/) | `regulog_runtime` | Engine interfaces, Soufflé / Squirrel / Python engines, LLM-driven dual-engine `ComplianceEngine` |
| [`regulog-llm`](packages/regulog-llm/) | `regulog_llm` | OpenAI and Ollama adapters, prompt builders |
| [`regulog-pipeline`](packages/regulog-pipeline/) | `regulog_pipeline` | PDF-to-rules agents and verification objects |
| [`regulog-integrations`](packages/regulog-integrations/) | `regulog_integrations` | LangChain, LangGraph, CrewAI, AutoGen and Claude Agent SDK adapters |
| [`regulog-cli`](packages/regulog-cli/) | `regulog_cli` | The `regulog` command |
| [`regulog-server`](packages/regulog-server/) | `regulog_server` | FastAPI service (`regulog-server`) |
| [`regulog`](packages/regulog/) | `regulog` | Meta-package that depends on all of the above |
| [`regulog-core/`](regulog-core/) (Rust) | crate `regulog_core` | Prototype vector index and SRF rule-file format |

Also: `documentation/` (the docs site), `docs/` (design notes), `examples/` (finance examples,
sample rules, notebooks), `scripts/screenshots/` (regenerates the images above from real runs) and
`.claude/skills/` (Claude Code skills used by `RegulogAgentOptions`).

Rule packs for specific regimes are separate distributions registered through the
`regulog.rule_packs` entry-point group. None ship in this repository.

---

## Development

```bash
uv sync --all-packages --all-extras
make test     # pytest for every package, and cargo test for the Rust crate
make lint     # ruff and cargo clippy
make docs     # mkdocs build --strict
```

## Contributing

Contributions are welcome, especially from people who know the rules: a review of an encoded rule
against its source is as valuable as code. Read [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). Report security issues privately as described in
[SECURITY.md](SECURITY.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

Dual-licensed, at your option, under the MIT License ([LICENSE](LICENSE)) or the Apache License,
Version 2.0 ([LICENSE-APACHE](LICENSE-APACHE)). Unless you state otherwise, any contribution you
intentionally submit is dual-licensed as above, without additional terms or conditions.
