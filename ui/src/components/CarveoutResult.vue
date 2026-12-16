<script setup lang="ts">
import { computed, ref } from 'vue'
import { api, CARVEOUT_RECORD_KIND, type CarveoutRun, type ReplayReport } from '../api'
import VerdictBadge from './VerdictBadge.vue'
import SectionTitle from './SectionTitle.vue'
import ReplayResult from './ReplayResult.vue'

const props = defineProps<{ run: CarveoutRun }>()

const replay = ref<ReplayReport | null>(null)
const replayError = ref('')
const replaying = ref(false)
const showUnknown = ref(false)

const r = computed(() => props.run.result)
const block = computed(() => r.value.carveout)
const facts = computed(() => block.value.facts)
const headline: Record<string, string> = {
  released: 'Released: the tool call may go ahead',
  blocked: 'Blocked before the tool ran',
  escalated: 'Escalated: a person must review it',
  refused: 'Refused',
}
const allVerified = computed(() => props.run.quoted.every((p) => p.sha256_verified))
const otherProvisions = computed(() =>
  props.run.provisions.filter((p) => !props.run.quoted.some((q) => q.provision_id === p.provision_id)),
)

async function doReplay() {
  replaying.value = true
  replayError.value = ''
  try {
    replay.value = await api.replay(props.run.proof_id, CARVEOUT_RECORD_KIND)
  } catch (e) {
    replayError.value = (e as Error).message
  } finally {
    replaying.value = false
  }
}
</script>

<template>
  <div class="space-y-4">
    <div class="card">
      <div class="flex flex-wrap items-center gap-3">
        <VerdictBadge :verdict="r.verdict" large />
        <h2 class="text-2xl font-semibold">{{ headline[r.verdict] ?? r.verdict }}</h2>
        <span class="chip border-gold bg-gold/10 text-gold-600">backed by carveout</span>
      </div>
      <p class="mt-2 text-sm text-ink/70">
        carveout pack <span class="mono">{{ run.pack }}</span> {{ block.pack_version }} ·
        tool call <span class="mono">{{ run.tool_call.tool }}</span>
        {{ run.tool_call.ran ? 'ran' : 'did not run' }} · retail client
      </p>
      <p class="mt-2 text-[13px] italic text-ink/70">{{ run.one_liner }}</p>
      <div v-if="r.verdict === 'escalated' && r.escalation_reasons.length" class="mt-3 rounded-md border border-escalated/40 bg-escalated/10 p-3">
        <p class="label text-escalated">Why it was escalated</p>
        <ul class="mt-1 list-disc pl-5 text-sm">
          <li v-for="e in r.escalation_reasons" :key="e">{{ e }}</li>
        </ul>
      </div>
      <p class="mt-3 rounded-md border border-escalated/40 bg-escalated/5 p-3 text-[13px]">
        {{ run.caveat }}
        <template v-if="!run.require_approved">
          This run trusts draft rules so the rule's reasoning is visible. With carveout's default
          (<span class="mono">require_approved</span>) the same call is
          <VerdictBadge :verdict="run.default_mode.verdict" />.
        </template>
      </p>
    </div>

    <div class="card">
      <SectionTitle title="The agent's tool call" hint="An AI adviser drafted this promotion and called send_promotion; regulog's ComplianceGate checked it first." />
      <blockquote class="rounded-md border-l-4 border-ink/30 bg-ink/5 px-3 py-2 text-sm">{{ run.text }}</blockquote>
      <details class="mt-2 text-[13px] text-ink/70">
        <summary class="cursor-pointer">The reply the agent got instead of a sent message</summary>
        <p class="mono mt-1 break-all text-[12px]">{{ run.tool_call.reply }}</p>
      </details>
    </div>

    <div class="card">
      <SectionTitle title="What the law says" hint="Verbatim statute text from carveout's pinned corpus, checked against its SHA-256." />
      <div class="space-y-2 rounded-md border-l-4 border-blocked bg-blocked/5 px-3 py-2">
        <p v-for="p in run.quoted" :key="p.provision_id" class="text-sm">
          <span class="mono font-semibold text-ink">{{ p.provision_id }}</span><br />
          “{{ p.text }}”
        </p>
        <p class="text-[12px] text-ink/55">
          sha256 {{ allVerified ? 'verified' : 'NOT verified' }} ·
          {{ run.quoted[0]?.licence }}
          <template v-if="run.quoted[0]?.source_url"> · <a :href="run.quoted[0].source_url!" class="underline" target="_blank" rel="noopener">source</a></template>
          <template v-if="run.quoted[0]?.as_of"> · as of {{ run.quoted[0].as_of }}</template>
        </p>
      </div>
      <details v-if="otherProvisions.length" class="mt-2 text-sm">
        <summary class="cursor-pointer text-ink/70">{{ otherProvisions.length }} more provision(s) the rule cites</summary>
        <ul class="mt-2 space-y-1">
          <li v-for="p in otherProvisions" :key="p.provision_id">
            <span class="mono text-[12px] font-semibold">{{ p.provision_id }}</span> {{ p.text }}
          </li>
        </ul>
      </details>
    </div>

    <div class="card">
      <SectionTitle title="Facts" hint="carveout decides on facts. Nothing is defaulted: a fact nobody supplied stays unknown." />
      <dl class="grid gap-x-4 gap-y-1 text-sm sm:grid-cols-[12rem_1fr]">
        <dt class="label pt-0.5">Supplied by the deployment</dt><dd>{{ facts.counts.supplied }}</dd>
        <dt class="label pt-0.5">Extracted from the text</dt><dd>{{ facts.counts.extracted }} ({{ facts.extractors.map((e) => e.name + (e.deterministic ? '' : ', unverified')).join('; ') }})</dd>
        <dt class="label pt-0.5">Unknown</dt><dd>{{ facts.counts.unknown }} of {{ facts.counts.declared }}</dd>
      </dl>
      <ul class="mt-3 space-y-1 text-sm">
        <li v-for="(e, name) in facts.extracted" :key="name">
          <span class="mono text-[12px] font-semibold">{{ name }} = {{ JSON.stringify(e.value) }}</span>
          <span class="text-ink/60"> · {{ e.evidence }}</span>
        </li>
      </ul>
      <button class="btn-ghost mt-3" @click="showUnknown = !showUnknown">
        {{ showUnknown ? 'Hide' : 'Show' }} unknown facts
      </button>
      <p v-if="showUnknown" class="mono mt-2 text-[12px] text-ink/60">{{ facts.unknown.join(', ') }}</p>
    </div>

    <div class="card">
      <SectionTitle title="Proof record" hint="carveout's decision_id is a hash of the decision record; replay re-runs carveout and must reproduce it." />
      <dl class="grid gap-x-4 gap-y-1 text-sm sm:grid-cols-[10rem_1fr]">
        <dt class="label pt-0.5">decision_id</dt><dd class="mono break-all">{{ run.decision_id }}</dd>
        <dt class="label pt-0.5">Pack digest</dt><dd class="mono break-all">{{ run.pack_digest }}</dd>
        <dt class="label pt-0.5">Proof id</dt><dd class="mono">{{ run.proof_id }}</dd>
        <dt class="label pt-0.5">Stored</dt><dd>{{ run.persisted ? 'yes, in the local proof store' : 'no' }}</dd>
      </dl>
      <div class="mt-3 flex items-center gap-3">
        <button class="btn-ghost" :disabled="!run.persisted || replaying" @click="doReplay">
          {{ replaying ? 'Replaying…' : 'Replay this proof' }}
        </button>
        <span v-if="replayError" class="text-sm text-blocked">{{ replayError }}</span>
      </div>
      <ReplayResult v-if="replay" :report="replay" class="mt-3" />
    </div>
  </div>
</template>
