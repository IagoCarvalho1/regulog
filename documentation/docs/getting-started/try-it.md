# Try it in a minute

No API keys, and no network once the install is done. You need Python 3.9+ and
[uv](https://docs.astral.sh/uv/). Nothing is on PyPI yet, so run regulog from a checkout:

```bash
git clone https://github.com/esploro-group/regulog && cd regulog
uv sync --all-packages --all-extras

uv run regulog demo      # the tour in your terminal
uv run regulog ui        # the same in your browser, on 127.0.0.1
uv run regulog guide     # commands, verdict JSON and exit codes, for coding agents
```

!!! note "Illustrative rules"
    The sample packs are short paraphrases of FCA rules written for this demo. They are not
    regulatory text, have not been reviewed by a regulator or a compliance professional, and are
    not legal advice. Facts are pulled from the text with a keyword heuristic.

## `regulog demo`

The demo runs seven steps against the bundled sample packs (step 5 uses a carveout pack) and writes proof records to a temporary
directory (`--proof-dir DIR` to keep them, `--json` for machine-readable output):

1. **Blocked.** A retail Bitcoin promotion with a £50 bonus and no risk warning. Two rules fire;
   the Datalog derivation shows which facts each rule matched, and an independently written audit
   checklist reaches the same answer.
2. **Released.** The same promotion with the risk warning and no bonus.
3. **Replayed.** The proof record from step 1 is re-run from its stored inputs; the rule-pack
   SHA-256 and the verdict match.
4. **An agent's tool call is blocked.** A scripted LangGraph agent (no LLM) proposes a
   `place_order` call for two requests. regulog's LangGraph adapter blocks the Bitcoin order and
   lets the index-fund order through.
5. **Backed by carveout.** An AI adviser's `send_promotion` tool call (the same Bitcoin
   promotion with a £50 bonus, to a UK retail client) is checked against carveout's draft
   `uk-financial-promotion` pack. regulog blocks it and shows the verbatim text of FSMA 2000
   s21(1), the facts supplied, extracted and unknown, and carveout's `decision_id`, which
   `regulog replay` reproduces. With carveout's default (draft rules not trusted) the same call
   is escalated. Skipped when `regulog-carveout` is not installed; see
   [carveout rule packs](../carveout.md).
6. **Fail closed.** Retrieval returns the top five of ten rules and misses the crypto rule. The
   request is escalated for a person to review, not released.
7. **Refused.** An outdated audit checklist and the Datalog rules disagree, so regulog refuses to
   give a verdict.

![Terminal output of regulog demo: seven numbered steps.](../assets/screenshots/regulog-demo.png)

## `regulog ui`

`regulog ui` starts a local server on `127.0.0.1:8765` and opens your browser. It is the same
FastAPI app as `regulog-server`, with the UI and a small sample API turned on. Options:
`--port 0` picks a free port, `--no-browser` skips opening it, `--proof-dir DIR` keeps the proof
records.

**Verify.** Pick a ready-made scenario or type your own text. You get the verdict, the rules that
fired with their text, the Datalog derivation, the audit trail, whether the two engines agreed,
and the proof record.

![The verify page with a blocked crypto promotion.](../assets/screenshots/ui-verify-blocked.png)

The scenarios cover a blocked and a released promotion, a suitability failure, missing
information, a retrieval miss (escalated) and engines that disagree (refused).

![A retrieval miss is escalated.](../assets/screenshots/ui-verify-escalated.png)

With `regulog[carveout]` installed, *Against statute text* adds the AI adviser's Bitcoin
promotion checked against carveout's draft `uk-financial-promotion` pack, marked "backed by
carveout": the verbatim FSMA s21(1) text, the facts supplied, extracted and unknown, and
carveout's `decision_id`, which replay reproduces. See [carveout rule packs](../carveout.md).

**Proof records.** List the stored records, open one as JSON and replay it.

![The proof records page with a replayed record.](../assets/screenshots/ui-proofs.png)

**Rules and retrieval.** Browse each pack's rules next to their Datalog, and see which rules
retrieval returns for a request and the words that matched. The matching is a semantic-search
score; the matched words are shown to explain it, and for short paraphrased rules they are often
common words.

![The rules page with a retrieval panel.](../assets/screenshots/ui-rules.png)

**Text to rules.** Run the ingestion pipeline on a bundled excerpt (or your own text). Offline mode
is deterministic extraction plus generic Datalog templates and is labelled as such. An LLM mode is
available only when `OPENAI_API_KEY` is set. Either way, a person must review the encoding.

![The text-to-rules page.](../assets/screenshots/ui-ingest.png)

**Adapters.** A snippet for each framework, and a live LangGraph run where an agent's tool call is
blocked.

![The adapters page with a live LangGraph run.](../assets/screenshots/ui-adapters.png)

**Server API.** A link to the OpenAPI docs at `/docs`.

### Safety of the local UI

- It binds to loopback by default. It has no authentication, so a non-loopback `--host` prints a
  warning.
- The browser never sends a file path; packs and excerpts are chosen by id, and text is limited in
  size.
- Error messages do not include server paths.

## Next

- [Using regulog from a coding agent](../reference/coding-agents.md)
- [CLI commands](../reference/cli-commands.md)
- [Integrations](../integrations/index.md)
