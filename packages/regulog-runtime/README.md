# regulog-runtime

Dual-engine reasoning runtime for the regulog compliance toolkit.

This distribution owns:

- **Engine ABCs** (`ExecutionEngine`, `DatalogEngine`, `AuditTrailEngine`) — the
  contracts that every reasoning backend in the regulog toolkit honours.
- **Concrete engines** — the Soufflé Datalog wrapper (`SouffleDatalogEngine`)
  and the Squirrel VM audit-trail wrapper (`SquirrelAuditEngine`) with a
  Python fallback for environments where Squirrel is not installed. A small
  adapter (`PythonDatalogEngine`) exposes the in-process
  `PythonDatalogBackend` from `regulog-core` behind the same ABC.
- **LLM proof generation** (`LLMProofGenerator`, `ProofGenerationContext`) —
  the abstract interface that concrete generators in `regulog-llm` implement.
- **Compliance orchestration** (`ComplianceEngine`,
  `ComplianceVerificationRequest`, `ComplianceVerificationResult`) — the
  end-to-end runtime that combines semantic search, LLM generation, and
  dual-engine execution into a single audit-ready result.
- **Generated-code containers** (`GeneratedComplianceProof`,
  `GeneratedDatalogCode`, `GeneratedSquirrelCode`) and **Arena artifacts**
  (`VerificationArtifact`, `ArenaMetrics`, `ProtocolConstraint`).

## Install

> **Not yet on PyPI.** Install from a source checkout: `uv sync --all-packages`
> at the repo root, or `pip install -e packages/regulog-runtime`. The `pip install` lines
> below show the intended package and extras names.

```bash
pip install regulog-runtime
```

`regulog-runtime` depends on `regulog-core` for the cross-engine `Fact`/`Rule`
interchange types and on `regulog-llm` (lazy-imported) for concrete LLM
generators. Soufflé and Squirrel are optional external binaries — the
runtime engines verify their presence at construction time and the Squirrel
wrapper falls back to a pure-Python interpreter when `sq` is not on `PATH`.

## Quick start

```python
from regulog_runtime import (
    ComplianceEngine,
    ComplianceVerificationRequest,
    SouffleDatalogEngine,
    SquirrelAuditEngine,
)

engine = ComplianceEngine(
    semantic_search=...,         # regulog-search instance
    datalog_engine=SouffleDatalogEngine(),
    audit_engine=SquirrelAuditEngine(),
    llm_generator=...,           # regulog-llm generator
)

result = await engine.verify_compliance(ComplianceVerificationRequest(
    user_message="I want to invest £50,000 in Bitcoin",
    client_profile={...},
    scenario={"product": "cryptocurrency", "amount": 50000},
))
```

## License

MIT OR Apache-2.0.
