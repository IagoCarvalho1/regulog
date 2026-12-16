# regulog-carveout

carveout rule packs as a regulog backend.

**carveout is the rulebook; regulog is the guard that consults it from inside an agent.**

`CarveoutVerifier` is a drop-in for `regulog_core.ComplianceVerifier`: the same
`verify(scenario, client_profile, ...)` returning a `ComplianceResult`. Pass it as `verifier=`
to any regulog adapter, or select a pack with `--rules-pack carveout:<pack-id>` (CLI) or
`"rules_pack": "carveout:<pack-id>"` (server).

```python
from regulog_carveout import CarveoutVerifier
from regulog_carveout.hero import HERO_DEPLOYMENT_FACTS, HERO_PROFILE, HERO_TEXT

verifier = CarveoutVerifier("uk-financial-promotion", facts=HERO_DEPLOYMENT_FACTS,
                            require_approved=False)       # what the draft rules say
result = verifier.check(HERO_TEXT, HERO_PROFILE)
print(result.verdict)                                      # blocked
print(result.violations[0]["provisions"][0]["text"])       # FSMA 2000 s21(1), verbatim
print(result.carveout["decision_id"])                      # carveout's reproducible id
```

- Verdicts: carveout `compliant` is `released`; `violation` is `blocked`; `escalate` and
  `not_applicable` are `escalated`. Nothing else is ever released.
- Facts: supplied (recommended), extracted by deterministic extractors
  (`regulog.uk-promotion/v1` for `uk-financial-promotion` and `uk-crypto-promotions`), or drafted
  by an optional LLM extractor. The record says which is which, and what stayed unknown.
- Proof records replay: `regulog replay` re-runs carveout and checks the `decision_id`.

carveout needs Python 3.10+ and is installed from GitHub
(`carveout @ git+https://github.com/esploro-group/carveout`). On 3.9 this package installs
without it and a carveout pack is reported as not installed.

carveout packs are drafts with no legal review. See
[the docs page](../../documentation/docs/carveout.md).
