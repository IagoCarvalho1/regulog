<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api, type PackDetail, type ReplayReport, type VerifyResponse } from '../api'
import VerdictBadge from './VerdictBadge.vue'
import SectionTitle from './SectionTitle.vue'
import DerivationTree from './DerivationTree.vue'
import EnginesPanel from './EnginesPanel.vue'
import RetrievalPanel from './RetrievalPanel.vue'
import ReplayResult from './ReplayResult.vue'

const props = defineProps<{ response: VerifyResponse; autoReplay?: boolean }>()

const pack = ref<PackDetail | null>(null)
const replay = ref<ReplayReport | null>(null)
const replayError = ref('')
const replaying = ref(false)

const r = computed(() => props.response.result)
const headline: Record<string, string> = {
  released: 'Released: the action may go ahead',
  blocked: 'Blocked before it happened',
  escalated: 'Escalated: a person must review it',
  refused: 'Refused: the engines disagree',
}

const fired = computed(() =>
  r.value.regulations_cited.map((id) => ({
    id,
    reg: pack.value?.regulations.find((x) => x.id === id),
  })),
)
const sha = computed(() => Object.values(props.response.rule_pack_digests ?? {})[0] ?? '')

watch(
  () => props.response,
  async (resp) => {
    replay.value = null
    replayError.value = ''
    pack.value = await api.pack(resp.pack.id)
    if (props.autoReplay) await doReplay()
  },
  { immediate: true },
)

async function doReplay() {
  replaying.value = true
  replayError.value = ''
  try {
    replay.value = await api.replay(r.value.proof_id, 'sample')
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
      </div>
      <p class="mt-2 text-sm text-ink/70">
        {{ response.pack.title }} · {{ r.regulations_considered.length }} rule(s) considered ·
        {{ r.violations.length }} violation(s) · compliant: <strong>{{ r.compliant ? 'true' : 'false' }}</strong>
      </p>
      <p v-if="response.scenario" class="mt-2 text-[13px] italic text-ink/70">{{ response.scenario.explain }}</p>
      <div v-if="r.escalation_reasons.length" class="mt-3 rounded-md border border-escalated/40 bg-escalated/10 p-3">
        <p class="label text-escalated">Why it was escalated</p>
        <ul class="mt-1 list-disc pl-5 text-sm">
          <li v-for="e in r.escalation_reasons" :key="e">{{ e }}</li>
        </ul>
      </div>
    </div>

    <div class="card">
      <SectionTitle title="Rules that fired" hint="Each violation cites the regulation behind it, not every rule considered." />
      <p v-if="!fired.length" class="text-sm text-ink/60">None.</p>
      <ul v-else class="space-y-2">
        <li v-for="f in fired" :key="f.id" class="rounded-md border-l-4 border-blocked bg-blocked/5 px-3 py-2">
          <div class="mono font-semibold text-ink">{{ f.id }}</div>
          <div class="text-sm">{{ f.reg?.text }}</div>
          <div v-if="f.reg?.source" class="text-[12px] text-ink/55">{{ f.reg.source }}</div>
        </li>
      </ul>
    </div>

    <div class="grid gap-4 lg:grid-cols-2">
      <div class="card">
        <SectionTitle title="Datalog derivation" hint="Which rule fired on which facts." />
        <DerivationTree :steps="r.derivation_steps" />
      </div>
      <div class="card">
        <SectionTitle title="Audit trail" hint="The human-readable checklist, written independently." />
        <ol class="space-y-1 text-sm">
          <li v-for="(line, i) in r.audit_trail" :key="i" class="flex gap-2">
            <span class="mono text-ink/40">{{ i + 1 }}.</span><span>{{ line }}</span>
          </li>
        </ol>
        <div class="mt-4 border-t border-line pt-3">
          <p class="label mb-1">Engines</p>
          <EnginesPanel :result="r" />
        </div>
      </div>
    </div>

    <div v-if="response.retrieval" class="card">
      <SectionTitle title="Retrieval" hint="The verifier only checks the rules retrieval returns; a miss escalates instead of releasing." />
      <RetrievalPanel :retrieval="response.retrieval" />
    </div>

    <div class="card">
      <SectionTitle title="Proof record" hint="Inputs, verdict, derivation and rule-pack hash, stored for replay." />
      <dl class="grid gap-x-4 gap-y-1 text-sm sm:grid-cols-[10rem_1fr]">
        <dt class="label pt-0.5">Proof id</dt><dd class="mono">{{ r.proof_id }}</dd>
        <dt class="label pt-0.5">Rule pack SHA-256</dt><dd class="mono break-all">{{ sha }}</dd>
        <dt class="label pt-0.5">Stored</dt><dd>{{ response.persisted ? 'yes, in the local proof store' : 'no' }}</dd>
      </dl>
      <div class="mt-3 flex items-center gap-3">
        <button class="btn-ghost" :disabled="!response.persisted || replaying" @click="doReplay">
          {{ replaying ? 'Replaying…' : 'Replay this proof' }}
        </button>
        <span v-if="replayError" class="text-sm text-blocked">{{ replayError }}</span>
      </div>
      <ReplayResult v-if="replay" :report="replay" class="mt-3" />
    </div>
  </div>
</template>
