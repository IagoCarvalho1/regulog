# regulog design notes

This directory holds design notes, worked examples and engine guides written
while regulog was being built. They are **not** the user documentation: for
installation, usage and API reference see the mkdocs site in
[`../documentation/`](../documentation/) (published at
<https://esploro-group.github.io/regulog/>).

Many of these notes predate the v0.3 split into `packages/*` and still use the
old `regulog.*` import paths and `python/regulog/` file layout. Treat them as
background on the design, not as runnable instructions.

They also describe intended designs, not results. Where a note gives a latency, an accuracy
figure, or says a design is "examination ready", that is a goal written at design time: none of
it has been measured or tested with a regulator. The [README status section](../README.md#status)
says what regulog does today.

## Architecture

- [architecture.md](architecture/architecture.md) - high-level system architecture
- [ARCHITECTURE-DECISION.md](architecture/ARCHITECTURE-DECISION.md) - key architectural decisions and rationale
- [DUAL-ENGINE-ARCHITECTURE.md](architecture/DUAL-ENGINE-ARCHITECTURE.md) - Soufflé + Squirrel dual-engine design
- [system-implementation-architecture.md](architecture/system-implementation-architecture.md) - implementation details
- [runtime-engine-abstractions.md](architecture/runtime-engine-abstractions.md) - engine interfaces
- [agentic-pdf-to-datalog-conversion.md](architecture/agentic-pdf-to-datalog-conversion.md) - PDF processing pipeline
- [multi-document-rule-generation-architecture.md](architecture/multi-document-rule-generation-architecture.md) - multi-document processing
- [data-processing-and-retrieval-pipeline.md](architecture/data-processing-and-retrieval-pipeline.md) - data processing and semantic search
- [vertical-classification-and-translation-systems.md](architecture/vertical-classification-and-translation-systems.md) - domain-specific translation
- [vertical-regulog-platform-architecture.md](architecture/vertical-regulog-platform-architecture.md) - per-vertical platform design
- [practical-implementation.md](architecture/practical-implementation.md) - practical implementation notes
- [implementation-architecture-and-phases.md](architecture/implementation-architecture-and-phases.md) - phased implementation approach

## Guides

- [souffle-engine-guide.md](guides/souffle-engine-guide.md) - using the optional Soufflé backend

## Worked examples

- [financial-advice-agent.md](examples/financial-advice-agent.md) - FCA-style financial advisory agent walkthrough
- [fca-advisory-bot-compliance.md](examples/fca-advisory-bot-compliance.md) - FCA rules for an advisory chatbot, expressed as Datalog and audit code
- [agent-reasoning-demo.md](examples/agent-reasoning-demo.md) - agent reasoning walkthrough
- [end-to-end-example.md](examples/end-to-end-example.md) - fair-lending end-to-end example
- [handling-ambiguous-rules.md](examples/handling-ambiguous-rules.md) - handling ambiguous or principle-based rules
- [llm-input-output-detail.md](examples/llm-input-output-detail.md) - what goes into and out of the LLM stage
- [negotiation-policy-example.md](examples/negotiation-policy-example.md) - multi-agent policy negotiation
- `fca_investment_bot_demo.py`, `fca_investment_bot_simulation.py` - standalone illustrative scripts

The FCA examples are illustrations of the approach. They are not legal advice
and have not been reviewed by the FCA or by a compliance professional.
