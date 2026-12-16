<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type IngestResult } from '../api'
import { route } from '../hash'
import SectionTitle from './SectionTitle.vue'

defineProps<{ llmAvailable: boolean }>()

const text = ref('')
const result = ref<IngestResult | null>(null)
const open = ref<Set<string>>(new Set())
const error = ref('')
const busy = ref(false)

async function run(mode: 'offline' | 'llm', useBundled = false) {
  busy.value = true
  error.value = ''
  try {
    result.value = await api.ingest(useBundled ? null : text.value, mode)
    if (useBundled) text.value = result.value.text
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

function toggle(id: string) {
  const s = new Set(open.value)
  if (s.has(id)) s.delete(id)
  else s.add(id)
  open.value = s
}

onMounted(() => run('offline', true).then(() => {
  if (route.value.params.get('run') !== '1') result.value = null
}))
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-[28rem_1fr]">
    <section class="card space-y-3">
      <h2 class="text-xl font-semibold">Regulation text to rules</h2>
      <p class="text-[13px] text-ink/65">
        The <code>regulog-pipeline</code> ingestion run on a bundled excerpt (a paraphrase of COBS 4.12A and 9.2), or on
        text you paste. PDFs go through the same steps with <code>regulog process file.pdf</code>.
      </p>
      <textarea v-model="text" rows="16" class="field mono" />
      <div class="flex flex-wrap gap-2">
        <button class="btn" :disabled="busy || !text.trim()" @click="run('offline')">{{ busy ? 'Running…' : 'Run offline' }}</button>
        <button class="btn-ghost" :disabled="busy || !llmAvailable" @click="run('llm')">Run with an LLM</button>
      </div>
      <p class="text-[12px] text-ink/55">
        <template v-if="llmAvailable">LLM mode sends the extracted rules to OpenAI with your OPENAI_API_KEY.</template>
        <template v-else>LLM mode is off: start the server with OPENAI_API_KEY set and regulog-llm[openai] installed to enable it.
          Nothing on this page needs a key.</template>
      </p>
    </section>

    <section class="min-w-0 space-y-4">
      <p v-if="error" class="card text-blocked">{{ error }}</p>
      <div v-if="!result" class="card text-ink/60">Press <strong>Run offline</strong> to extract candidate rules.</div>
      <template v-else>
        <div class="card">
          <SectionTitle title="What ran" :hint="`Mode: ${result.mode} (deterministic extraction and template skeletons, no LLM)`" />
          <ol class="list-decimal space-y-1 pl-5 text-sm">
            <li v-for="s in result.steps" :key="s">{{ s }}</li>
          </ol>
          <p class="mt-3 rounded-md border border-gold/40 bg-gold/10 p-2 text-[13px]">{{ result.note }}</p>
        </div>
        <div class="card">
          <SectionTitle :title="`${result.rules.length} candidate rules`" hint="Click a row to see its template Datalog skeleton." />
          <table class="w-full text-sm">
            <thead>
              <tr class="text-left">
                <th class="label py-1 pr-3">Section</th><th class="label py-1 pr-3">Text</th>
                <th class="label py-1 pr-3">Type</th><th class="label py-1 pr-3">Category</th><th class="label py-1">Conf.</th>
              </tr>
            </thead>
            <tbody>
              <template v-for="r in result.rules" :key="r.rule_id">
                <tr class="cursor-pointer border-t border-line align-top hover:bg-paper" @click="toggle(r.rule_id)">
                  <td class="mono py-1.5 pr-3">{{ r.section || '–' }}</td>
                  <td class="py-1.5 pr-3">{{ r.text }}</td>
                  <td class="py-1.5 pr-3"><span class="chip border-ink/20 text-ink">{{ r.rule_type }}</span></td>
                  <td class="py-1.5 pr-3">{{ r.category }}</td>
                  <td class="mono py-1.5">{{ r.confidence?.toFixed(2) ?? '–' }}</td>
                </tr>
                <tr v-if="open.has(r.rule_id)">
                  <td colspan="5" class="pb-3">
                    <p class="label mb-1">Template skeleton (generic, not a reviewed encoding)</p>
                    <pre class="mono overflow-x-auto rounded bg-ink-900 p-3 text-paper/90">{{ r.datalog_skeleton }}</pre>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>
        <div v-if="result.llm" class="card">
          <SectionTitle title="LLM output" />
          <p v-if="!result.llm.ran" class="text-sm text-ink/70">{{ result.llm.reason }}</p>
          <template v-else>
            <p class="text-sm text-escalated">{{ result.llm.warning }} Model: {{ result.llm.model }}</p>
            <pre class="mono mt-2 overflow-x-auto rounded bg-ink-900 p-3 text-paper/90">{{ result.llm.datalog }}</pre>
          </template>
        </div>
      </template>
    </section>
  </div>
</template>
