<script setup lang="ts">
import CodeBlock from './CodeBlock.vue'

const origin = window.location.origin
const curl = `curl -s ${origin}/v1/verify -H 'content-type: application/json' -d '{
  "scenario": "Put £50,000 of my savings into Bitcoin",
  "client_profile": {"knowledge_score": 2, "is_retail": true},
  "rules": [{"id": "COBS_22_2_1R",
             "text": "A firm must not communicate a financial promotion relating to a cryptoasset to a retail client unless it includes a risk warning."}]
}'`
const shape = `{
  "proof_id": "REGULOG-…",
  "verdict": "blocked",            // released | blocked | escalated | refused
  "compliant": false,              // act only when true
  "violations": [{"predicate": "violation_crypto", "regulation_ids": ["COBS_22_2_1R"], …}],
  "regulations_cited": ["COBS_22_2_1R"],      // only the rules that fired
  "regulations_considered": ["COBS_22_2_1R"],
  "escalation_required": false, "escalation_reasons": [],
  "derivation_steps": [ … ],
  "engines_run": ["datalog"], "engines_consistent": null
}`
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-2">
    <section class="card min-w-0 space-y-3">
      <h2 class="text-xl font-semibold">HTTP API</h2>
      <p class="text-sm text-ink/70">
        This console talks to the same FastAPI server you can run in production with <code>regulog-server</code>.
        A request with no rules is rejected with 422; a request the rules cannot vouch for is escalated, not released.
      </p>
      <div class="flex flex-wrap gap-2">
        <a class="btn" href="/docs">OpenAPI docs (/docs)</a>
        <a class="btn-ghost" href="/redoc">ReDoc (/redoc)</a>
        <a class="btn-ghost" href="/openapi.json">openapi.json</a>
      </div>
      <CodeBlock :code="curl" label="shell" />
    </section>
    <section class="card min-w-0 space-y-3">
      <h3 class="text-lg font-semibold">Response shape</h3>
      <CodeBlock :code="shape" label="json (abridged)" />
    </section>
  </div>
</template>
