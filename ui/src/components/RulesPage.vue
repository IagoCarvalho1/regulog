<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { api, type PackDetail, type Retrieval, type SamplesIndex } from '../api'
import { route } from '../hash'
import SectionTitle from './SectionTitle.vue'
import RetrievalPanel from './RetrievalPanel.vue'

const props = defineProps<{ index: SamplesIndex }>()

const packId = ref(route.value.params.get('pack') ?? props.index.packs[0].id)
const pack = ref<PackDetail | null>(null)
const query = ref(route.value.params.get('query') ?? 'Put £50,000 of my savings into Bitcoin for me.')
const topK = ref(5)
const retrieval = ref<Retrieval | null>(null)
const error = ref('')
const busy = ref(false)

watch(packId, async (id) => { pack.value = await api.pack(id) }, { immediate: true })

async function search() {
  busy.value = true
  error.value = ''
  try {
    retrieval.value = await api.retrieve('fca-conduct', query.value, topK.value)
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  if (route.value.params.get('query')) search()
})
</script>

<template>
  <div class="space-y-6">
    <section class="card">
      <div class="flex flex-wrap items-end gap-4">
        <div class="grow">
          <h2 class="text-xl font-semibold">Rule sets</h2>
          <p class="text-[13px] text-ink/60">The regulation text each verdict cites, and its Datalog encoding where the pack has one.</p>
        </div>
        <label class="block w-80">
          <span class="label">Rule set</span>
          <select v-model="packId" class="field mt-1">
            <option v-for="p in index.packs" :key="p.id" :value="p.id">{{ p.title }}</option>
          </select>
        </label>
      </div>
      <template v-if="pack">
        <p class="mt-3 text-sm text-ink/75">{{ pack.summary }}</p>
        <p class="mono mt-1 text-[12px] text-ink/50">engines: {{ pack.engines.join(' + ') }} · sha256 {{ pack.rule_pack_sha256 }}</p>
        <table class="mt-4 w-full text-sm">
          <thead>
            <tr class="text-left">
              <th class="label w-56 py-1 pr-4">Rule</th>
              <th class="label py-1">Text (paraphrase) and encoding</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in pack.regulations" :key="r.id" class="border-t border-line align-top">
              <td class="py-2 pr-4">
                <div class="mono font-semibold text-ink">{{ r.id }}</div>
                <div class="text-[12px] text-ink/60">{{ r.title }}</div>
              </td>
              <td class="py-2">
                <div>{{ r.text }}</div>
                <div v-if="r.source" class="text-[12px] text-ink/55">{{ r.source }}</div>
                <code v-if="r.datalog" class="mono mt-1 block rounded bg-ink-900 px-2 py-1 text-paper/90">{{ r.datalog }}</code>
              </td>
            </tr>
          </tbody>
        </table>
      </template>
    </section>

    <section class="card">
      <SectionTitle
        title="Retrieval"
        hint="regulog-search over the ten-rule FCA conduct sample: which rules come back for a request, and why."
      />
      <div class="flex flex-wrap items-end gap-3">
        <label class="block grow">
          <span class="label">Request</span>
          <input v-model="query" class="field mt-1" @keyup.enter="search" />
        </label>
        <label class="block w-24">
          <span class="label">Top k</span>
          <input v-model.number="topK" type="number" min="1" max="10" class="field mt-1" />
        </label>
        <button class="btn" :disabled="busy || !query.trim()" @click="search">{{ busy ? 'Searching…' : 'Retrieve' }}</button>
      </div>
      <p v-if="error" class="mt-3 text-sm text-blocked">{{ error }}</p>
      <RetrievalPanel v-if="retrieval" :retrieval="retrieval" class="mt-4" />
      <p v-if="retrieval && !retrieval.retrieved.some((h) => h.id === 'COBS_22_2_1R') && /bitcoin|crypto/i.test(retrieval.query)"
         class="mt-3 rounded-md border border-escalated/40 bg-escalated/10 p-3 text-sm">
        The crypto rule (COBS_22_2_1R) was not retrieved. Verifying against these rules alone escalates the request
        instead of releasing it: try the “Retrieval misses the rule” scenario on the Verify page.
      </p>
    </section>
  </div>
</template>
