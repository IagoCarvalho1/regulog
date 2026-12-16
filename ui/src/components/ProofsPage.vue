<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type ProofSummary, type ReplayReport } from '../api'
import { route } from '../hash'
import VerdictBadge from './VerdictBadge.vue'
import ReplayResult from './ReplayResult.vue'

const proofs = ref<ProofSummary[]>([])
const selected = ref<ProofSummary | null>(null)
const record = ref<Record<string, unknown> | null>(null)
const report = ref<ReplayReport | null>(null)
const error = ref('')
const busy = ref(false)

async function refresh() {
  error.value = ''
  try {
    proofs.value = (await api.proofs(100)).proofs
  } catch (e) {
    error.value = (e as Error).message
  }
}

async function open(p: ProofSummary) {
  selected.value = p
  report.value = null
  record.value = (await api.proof(p.proof_id)).record
}

async function doReplay() {
  if (!selected.value) return
  busy.value = true
  error.value = ''
  try {
    report.value = await api.replay(selected.value.proof_id, selected.value.kind)
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  await refresh()
  if (route.value.params.get('open') === 'latest' && proofs.value.length) {
    await open(proofs.value[0])
    if (route.value.params.get('replay') === '1') await doReplay()
  }
})
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-[26rem_1fr]">
    <section class="min-w-0">
      <div class="mb-2 flex items-center justify-between">
        <h2 class="text-xl font-semibold">Proof records</h2>
        <button class="btn-ghost" @click="refresh">Refresh</button>
      </div>
      <p class="mb-3 text-[13px] text-ink/60">
        Every verdict is stored with its inputs, derivation and rule-pack SHA-256. Replay re-runs it
        and checks the verdict and the rules are unchanged.
      </p>
      <p v-if="!proofs.length" class="card text-sm text-ink/60">No proofs yet: run a verification first.</p>
      <ul class="space-y-2">
        <li v-for="p in proofs" :key="p.proof_id">
          <button
            class="w-full rounded-md border bg-white px-3 py-2 text-left hover:border-gold"
            :class="selected?.proof_id === p.proof_id ? 'border-gold ring-2 ring-gold/25' : 'border-line'"
            @click="open(p)"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="mono truncate text-ink">{{ p.proof_id }}</span>
              <VerdictBadge :verdict="p.verdict" />
            </div>
            <div class="mt-0.5 truncate text-[12px] text-ink/60">{{ p.rule_pack }} · {{ p.text }}</div>
          </button>
        </li>
      </ul>
    </section>

    <section class="min-w-0">
      <p v-if="error" class="card mb-4 text-blocked">{{ error }}</p>
      <div v-if="selected && record" class="card space-y-3">
        <div class="flex flex-wrap items-center gap-3">
          <h3 class="mono text-base font-semibold">{{ selected.proof_id }}</h3>
          <VerdictBadge :verdict="selected.verdict" />
          <span class="text-[12px] text-ink/55">{{ selected.evaluated_at }}</span>
          <button class="btn ml-auto" :disabled="busy" @click="doReplay">{{ busy ? 'Replaying…' : 'Replay' }}</button>
        </div>
        <ReplayResult v-if="report" :report="report" />
        <pre class="mono max-h-[36rem] overflow-auto rounded-md border border-line bg-paper p-3 text-ink-900">{{ JSON.stringify(record, null, 2) }}</pre>
      </div>
      <div v-else class="card text-ink/60">Open a proof record to see it and replay it.</div>
    </section>
  </div>
</template>
