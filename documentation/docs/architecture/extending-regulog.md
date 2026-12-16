# Extending regulog

Three extension points, three different effort levels:

| Extension | Where it goes | Effort | When you need this |
| --- | --- | --- | --- |
| [Add a framework adapter](#1-add-a-framework-adapter) | `packages/regulog-integrations/src/regulog_integrations/<framework>.py` | small | Your team uses a framework regulog does not yet ship for. |
| [Swap the reasoning backend](#2-swap-the-reasoning-backend) | `python/regulog/backends/<backend>.py` | medium | You need Soufflé in production, or a custom Datalog dialect, or a non-Datalog evaluator as the second engine. |
| [Add an LLM adapter](#3-add-an-llm-adapter) | `python/regulog/llm/<provider>_adapter.py` | small | You're using a provider that isn't OpenAI or Ollama. |

This page is the contract reference for each. None of these require touching `ComplianceVerifier` itself — that is the invariant.

---

## 1. Add a framework adapter

An adapter is a thin translation layer. It must expose a way to:

1. Accept a framework-native invocation (BaseTool call, graph node, MCP tool, …).
2. Build a `ClientProfile` and a scenario string.
3. Call `ComplianceVerifier.verify(...)` and return the result in the framework's expected shape.

It must **not** replicate verification logic, parse Datalog itself, or assume anything about the regulation set.

### Reference contract

```python
# packages/regulog-integrations/src/regulog_integrations/myframework.py
"""MyFramework integration for regulog.

Optional dependency: `pip install regulog[myframework]`
"""

from typing import Any, Dict, Optional

from regulog_core import ComplianceVerifier, ClientProfile

try:
    from myframework import Tool  # whatever your framework's tool primitive is
    MYFRAMEWORK_AVAILABLE = True
except ImportError:
    MYFRAMEWORK_AVAILABLE = False
    Tool = object


class RegulogMyFrameworkTool(Tool if MYFRAMEWORK_AVAILABLE else object):
    name = "regulog_compliance"
    description = "Verify a scenario against regulations and return a proof."

    def __init__(self, verifier: Optional[ComplianceVerifier] = None):
        if not MYFRAMEWORK_AVAILABLE:
            raise ImportError("MyFramework not installed. `pip install regulog[myframework]`")
        super().__init__()
        self._verifier = verifier or ComplianceVerifier()

    async def run(self, scenario: str, client_profile: Dict[str, Any]) -> Dict[str, Any]:
        profile = ClientProfile(
            knowledge_score=client_profile.get("knowledge_score", 3),
            liquid_assets=client_profile.get("liquid_assets", 0),
            age=client_profile.get("age", 35),
            risk_tolerance=client_profile.get("risk_tolerance", "medium"),
            is_retail=client_profile.get("is_retail", True),
        )
        result = await self._verifier.verify(scenario=scenario, client_profile=profile)
        return {
            "compliant": result.compliant,
            "violations": result.violations,
            "regulations_cited": result.regulations_cited,
            "proof_id": result.proof_id,
        }
```

Five rules for adapters that have held up in production:

1. **`pytest.importorskip` your framework.** Your adapter must not crash imports for users who do not install your framework.
2. **Accept an optional `verifier=` argument.** Tests will substitute their own.
3. **Translate at the boundary, not in the middle.** Build the `ClientProfile` once; never pass framework objects deeper than the adapter file.
4. **Return the shared result dict.** Call `regulog_integrations.base.verify_payload`: it returns the same dict every adapter returns, and fails closed (an `escalated` result) instead of raising.
5. **Add an end-to-end test** in `packages/regulog-integrations/tests/test_e2e_<framework>.py` that builds a real agent in the framework, driven by the framework's own offline or scripted model, and shows a blocked, a released and a fail-closed case. The five existing `test_e2e_*.py` files are templates. Add the framework to the matrix in `.github/workflows/integrations.yml`.

### Wire it into the package

Append your module to [`regulog/integrations/__init__.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/__init__.py):

```python
try:
    from regulog_integrations import myframework as _myframework
    __all__.append("myframework")
except ImportError:
    pass
```

Add an extras entry to `pyproject.toml`:

```toml
[project.optional-dependencies]
myframework = ["myframework>=X.Y"]
```

Add a documentation page at `documentation/docs/integrations/myframework.md` and an entry in `mkdocs.yml`.

---

## 2. Swap the reasoning backend

The reasoning backend implements three operations: add facts, add rules, run inference.

### Backend contract

```python
# python/regulog/backends/my_backend.py
from typing import Any, Dict, List
from regulog_core import Fact, Rule, DatalogProof


class MyBackend:
    def __init__(self) -> None: ...

    def add_fact(self, fact: Fact) -> None: ...
    def add_facts(self, facts: List[Fact]) -> None: ...
    def add_rule(self, rule: Rule) -> None: ...

    def parse(self, program: str) -> None:
        """Optional: parse a string Datalog program and add its facts and rules."""

    def run(self) -> DatalogProof:
        """Run inference and return facts, derived facts, violations, and derivation steps."""
```

The `Fact`, `Rule`, and `DatalogProof` shapes are the cross-backend interchange types — defined in [`backends/python_native.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-core/src/regulog_core/backend.py). A custom backend implements its own evaluator but emits the same proof structure.

### Where the verifier wires it in

`ComplianceVerifier._run_datalog_verification` builds a backend instance per call:

```python
backend = PythonDatalogBackend()  # ← here
backend.add_fact(...)
...
proof = backend.run()
```

To swap, either:

- **Subclass** `ComplianceVerifier` and override `_run_datalog_verification` to construct your backend.
- **Pass the backend in** by extending the verifier with a `backend_factory` constructor parameter (the cleaner long-term path; not yet implemented in upstream — open a PR).

### Backends already designed for this slot

| Backend | Role | Status |
| --- | --- | --- |
| `PythonDatalogBackend` | Default, pure-Python forward-chaining evaluator. | Shipped. |
| Soufflé wrapper | Compiled Datalog evaluator; production engine A. | External; wrap with `subprocess` and emit `DatalogProof` from its output. |
| Squirrel runtime | Goal-directed audit-trace evaluator; production engine B. | Implementation lives outside this repo for licensing reasons; the consensus check (see [Dual-Engine Design](dual-engine.md)) compares its output to engine A's. |

### Test pattern

Every backend should pass the same conformance test: given a small fact/rule set, the violations and derived facts must match the Python-native baseline. See `tests/unit/test_python_native_backend.py` (template; add equivalent for your backend).

---

## 3. Add an LLM adapter

LLM adapters in `regulog.llm` are used by the agent pipeline (extraction, conflict resolution, logic synthesis), **not** by the verification core. Verification has no LLM in the loop.

### LLM adapter contract

```python
# python/regulog/llm/myprovider_adapter.py
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class MyProviderMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


class MyProviderAdapter:
    def __init__(self, model: str, api_key: Optional[str] = None): ...

    async def generate(
        self,
        messages: List[MyProviderMessage],
        *,
        temperature: float = 0.0,
        max_tokens: int = 1024,
    ) -> str:
        """Return the assistant text. Raise on error — do not silently return empty."""
```

The two existing adapters ([`ollama_adapter.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-llm/src/regulog_llm/ollama.py), [`openai_generator.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-llm/src/regulog_llm/openai.py)) are the templates. Match their public method names so the agent code can be parameterised on adapter without `if/elif`.

### Wire it in

Add the optional dependency to `pyproject.toml`:

```toml
llm = [
    "openai>=1.0.0",
    "ollama>=0.1.0",
    "myprovider>=X.Y",
]
```

Re-export in [`regulog/llm/__init__.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-llm/src/regulog_llm/__init__.py).

Add a unit test in `tests/unit/test_myprovider_adapter.py` that mocks the provider client and exercises `generate()`.

---

## Things you should *not* extend

A short list, given over time by people whose first instinct was the wrong one:

- **Do not add a probabilistic-confidence field to `ComplianceResult`.** The whole point is provability. If your use case needs scoring, add it in your application layer downstream of the verifier — never inside it.
- **Do not let an adapter call an LLM during `verify()`.** Adapters translate; they do not reason. Reasoning belongs in the verification core (deterministic) or upstream (in the agent loop, where the LLM's output is *input* to verification, not part of it).
- **Do not silently fall back from one engine to the other.** Disagreement is a signal — handle it explicitly in your application. See [Dual-Engine Design → The consensus rule](dual-engine.md#the-consensus-rule).

---

## Reading next

- [Architecture Overview](overview.md) — the layered structure these extension points fit into.
- [Dual-Engine Design](dual-engine.md) — what backends are expected to deliver as a pair.
- [Predicate-Signature Index](predicate-signature-index.md) — extending retrieval rather than reasoning.
- Source: [`integrations/base.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-integrations/src/regulog_integrations/base.py), [`backends/python_native.py`](https://github.com/esploro-group/regulog/blob/main/packages/regulog-core/src/regulog_core/backend.py), [`llm/`](https://github.com/esploro-group/regulog/tree/main/python/regulog/llm).
