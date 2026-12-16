<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { api, CARVEOUT_SCENARIO, type CarveoutRun, type ClientProfile, type SamplesIndex, type VerifyResponse } from '../api'
import { route } from '../hash'
import ScenarioList from './ScenarioList.vue'
import ProfileFields from './ProfileFields.vue'
import ResultView from './ResultView.vue'
import CarveoutResult from './CarveoutResult.vue'

const props = defineProps<{ index: SamplesIndex }>()

const DEFAULT_PROFILE: ClientProfile = {
  knowledge_score: 3, liquid_assets: 0, age: 35, risk_tolerance: 'medium', is_retail: true,
}

const scenarioId = ref<string | null>(null)
const packId = ref(props.index.packs[0]?.id ?? '')
const text = ref('')
const profile = ref<ClientProfile>({ ...DEFAULT_PROFILE })
const staleAudit = ref(false)
const retrieval = ref<'all' | 'top_k'>('all')
const response = ref<VerifyResponse | null>(null)
const carveout = ref<CarveoutRun | null>(null)
const carveoutText = ref('')
const trustDraft = ref(true)
const loading = ref(false)
const error = ref('')

const pack = computed(() => props.index.packs.find((p) => p.id === packId.value))
const isVerifierPack = computed(() => pack.value?.engines.length === 1)

function load(id: string) {
  const s = props.index.scenarios.find((x) => x.id === id)
  if (!s) return
  scenarioId.value = s.id
  packId.value = s.pack_id
  text.value = s.text
  profile.value = { ...DEFAULT_PROFILE, ...s.client_profile }
  staleAudit.value = s.stale_audit
  retrieval.value = s.retrieval
}

async function runCarveout() {
  scenarioId.value = CARVEOUT_SCENARIO
  loading.value = true
  error.value = ''
  try {
    carveout.value = await api.carveoutRun({
      text: carveoutText.value.trim() ? carveoutText.value : null,
      require_approved: !trustDraft.value,
    })
    if (!carveoutText.value.trim()) carveoutText.value = carveout.value.text
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    loading.value = false
  }
}

async function run() {
  loading.value = true
  error.value = ''
  carveout.value = null
  if (scenarioId.value === CARVEOUT_SCENARIO) scenarioId.value = null
  try {
    response.value = await api.verify({
      scenario_id: scenarioId.value,
      pack_id: packId.value,
      text: text.value,
      client_profile: profile.value,
      stale_audit: staleAudit.value,
      retrieval: retrieval.value,
    })
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    loading.value = false
  }
}

function pick(id: string) {
  if (id === CARVEOUT_SCENARIO) {
    runCarveout()
    return
  }
  load(id)
  run()
}

// Editing the request detaches it from the ready-made scenario.
watch([packId, text], () => {
  if (scenarioId.value === CARVEOUT_SCENARIO) return
  const s = props.index.scenarios.find((x) => x.id === scenarioId.value)
  if (s && (s.pack_id !== packId.value || s.text !== text.value)) scenarioId.value = null
})

onMounted(() => {
  const id = route.value.params.get('scenario')
  if (id) pick(id)
  else load(props.index.scenarios[0].id)
})
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-[22rem_1fr]">
    <aside class="space-y-5">
      <section>
        <h2 class="mb-2 text-xl font-semibold">Try a scenario</h2>
        <ScenarioList :scenarios="index.scenarios" :selected="scenarioId" @select="pick" />
      </section>

      <section>
        <h2 class="mb-2 text-xl font-semibold">Against statute text</h2>
        <button
          class="w-full rounded-md border bg-white px-3 py-2 text-left transition hover:border-gold disabled:opacity-60"
          :class="scenarioId === CARVEOUT_SCENARIO ? 'border-gold ring-2 ring-gold/25' : 'border-line'"
          :disabled="!index.carveout_available"
          @click="pick(CARVEOUT_SCENARIO)"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="text-sm font-medium text-ink">AI adviser's Bitcoin promotion with a £50 bonus</span>
            <span class="inline-flex items-center rounded bg-blocked px-1.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-white">blocked</span>
          </div>
          <div class="mt-1 flex flex-wrap gap-1">
            <span class="chip border-gold bg-gold/10 text-gold-600">backed by carveout</span>
            <span class="chip border-ink/15 text-ink/60">uk-financial-promotion</span>
            <span class="chip border-gold/40 text-gold-600">FSMA s21</span>
          </div>
          <p v-if="!index.carveout_available" class="mt-1 text-[12px] text-ink/60">
            Needs regulog[carveout]: <span class="mono">uv sync --all-packages --all-extras</span> (Python 3.10+).
          </p>
        </button>
        <div v-if="scenarioId === CARVEOUT_SCENARIO" class="card mt-2 space-y-3">
          <label class="block">
            <span class="label">The promotion the agent drafted</span>
            <textarea v-model="carveoutText" rows="4" class="field mt-1" />
          </label>
          <label class="flex items-center gap-2 text-sm">
            <input v-model="trustDraft" type="checkbox" class="h-4 w-4 accent-ink" />
            Trust draft rules (carveout's default escalates them)
          </label>
          <button class="btn w-full justify-center" :disabled="loading" @click="runCarveout">
            {{ loading ? 'Checking…' : 'Check the tool call' }}
          </button>
        </div>
      </section>

      <section class="card space-y-3">
        <h3 class="text-lg font-semibold">Or write your own</h3>
        <label class="block">
          <span class="label">Rule set</span>
          <select v-model="packId" class="field mt-1">
            <option v-for="p in index.packs" :key="p.id" :value="p.id">{{ p.title }}</option>
          </select>
        </label>
        <p v-if="pack" class="text-[12px] text-ink/60">{{ pack.summary }}</p>
        <label class="block">
          <span class="label">{{ pack?.input_label ?? 'Text' }}</span>
          <textarea v-model="text" rows="5" class="field mt-1" placeholder="Paste a draft promotion or an agent's proposed action" />
        </label>
        <ProfileFields v-model="profile" />
        <label v-if="!isVerifierPack" class="flex items-center gap-2 text-sm">
          <input v-model="staleAudit" type="checkbox" class="h-4 w-4 accent-ink" />
          Use the stale audit checklist (shows engine disagreement)
        </label>
        <label v-else class="block">
          <span class="label">Rules checked</span>
          <select v-model="retrieval" class="field mt-1">
            <option value="all">All rules in the pack</option>
            <option value="top_k">Only the top 5 retrieved</option>
          </select>
        </label>
        <button class="btn w-full justify-center" :disabled="loading || !text.trim()" @click="run">
          {{ loading ? 'Verifying…' : 'Verify' }}
        </button>
      </section>
    </aside>

    <section class="min-w-0">
      <p v-if="error" class="card text-blocked">{{ error }}</p>
      <CarveoutResult v-else-if="carveout && scenarioId === CARVEOUT_SCENARIO" :run="carveout" />
      <ResultView v-else-if="response" :response="response" />
      <div v-else class="card text-ink/60">
        Pick a scenario on the left, or write a request and press <strong>Verify</strong>.
      </div>
    </section>
  </div>
</template>
