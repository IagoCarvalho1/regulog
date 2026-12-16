# Using regulog from a coding agent

regulog is meant to be driven by coding agents such as Claude Code, Codex or Cursor as well as by
people. Three entry points say the same thing in different forms:

- `regulog guide` (text) and `regulog guide --json` (schema `regulog.guide/v1`): commands,
  inputs, the verdict JSON shape, exit codes and a worked example.
- [`AGENTS.md`](https://github.com/esploro-group/regulog/blob/main/AGENTS.md) at the repository
  root: using the CLI, server and adapters, and how to contribute.
- [`llms.txt`](https://github.com/esploro-group/regulog/blob/main/llms.txt): an index of the
  docs and code for language models.

## Conventions

- Every data command takes `--json`. JSON goes to stdout; logs and warnings go to stderr.
- A verdict has the same `regulog.verdict/v1` shape from `regulog verify --json`,
  `POST /v1/verify`, the framework adapters and `ComplianceResult.to_dict()`.
- Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | released (compliant), or the command succeeded |
| `1` | not released: `blocked`, `escalated` or `refused`; or a replay did not reproduce |
| `2` | invalid input or arguments |
| `3` | an optional component is missing; an install hint is printed to stderr |

```bash
uv run regulog verify --json --sample crypto-promotions \
  --scenario "Get a £50 bonus when you buy your first Bitcoin!" --client '{"is_retail": true}'
echo $?   # 1: blocked
```

## The verdict

| Field | Meaning |
| --- | --- |
| `schema` | `"regulog.verdict/v1"` |
| `verdict` | `released`, `blocked`, `escalated` or `refused` |
| `compliant` | `true` only when `verdict` is `released` |
| `violations` | Each violation's predicate, arguments, message and `regulation_ids` |
| `regulations_cited` | The rules that fired, and only those |
| `regulations_considered` | Every rule that was evaluated |
| `regulations_retrieved` | What retrieval returned, when a search step ran |
| `escalation_required`, `escalation_reasons` | Why regulog cannot vouch for the request |
| `derivation_steps` | The derived fact, the rule, the variable substitution and the source rule ids |
| `audit_trail` | The second engine's human-readable checks, when it ran |
| `engines_run` | For example `["datalog"]` or `["datalog", "audit-checklist"]` |
| `engines_consistent` | `null` if one engine ran; `true` or `false` if two ran |
| `proof_id` | Identifier of the proof record |

### Acting on it

- Act only when `verdict` is `released`. Treat `escalated` and `refused` like `blocked`: do not
  take the action; hand it to a person with the reasons.
- regulog fails closed. No rules, an unrecognised product, a high-risk product that no evaluated
  rule covers (for example because retrieval missed it) or missing facts give `escalated`, never
  `released`. `ComplianceVerifier(on_no_relevant_rule=...)` takes `"escalate"` (the default),
  `"block"` or `"allow"`.
- A verdict is only as good as the rules and the facts extracted from the request. The sample
  rules are illustrative paraphrases. Never present a verdict as legal advice or as certain.

## A full example

`regulog guide` prints a verdict frozen from a real run:

```bash
uv run regulog guide --json | python -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["verdict_example"], indent=2))'
```
