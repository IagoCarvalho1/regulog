<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type AdapterResult, type SamplesIndex } from '../api'
import { route } from '../hash'
import CodeBlock from './CodeBlock.vue'
import VerdictBadge from './VerdictBadge.vue'

defineProps<{ index: SamplesIndex }>()

const result = ref<AdapterResult | null>(null)
const error = ref('')
const busy = ref(false)

async function run() {
  busy.value = true
  error.value = ''
  try {
    result.value = await api.adapterRun()
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  if (route.value.params.get('run') === '1') run()
})
</script>

<template>
  <div class="space-y-6">
    <section class="card">
      <div class="flex flex-wrap items-start gap-4">
        <div class="grow">
          <h2 class="text-xl font-semibold">A live LangGraph agent, gated by regulog</h2>
          <p class="mt-1 text-[13px] text-ink/65">
            A real LangGraph run, no LLM: a scripted adviser agent proposes a <code>place_order</code> tool call; the
            <code>regulog_check</code> node runs regulog's LangGraph adapter
            (<code>build_compliance_graph</code>) over the ten-rule FCA sample, and the tool runs only if the verdict is compliant.
          </p>
        </div>
        <button class="btn" :disabled="busy" @click="run">{{ busy ? 'Running…' : 'Run the agent' }}</button>
      </div>
      <p v-if="error" class="mt-3 text-sm text-blocked">{{ error }}</p>
      <div v-if="result" class="mt-4 grid gap-4 md:grid-cols-2">
        <div v-for="run in result.runs" :key="run.request_id" class="rounded-md border border-line bg-paper p-4">
          <div class="flex items-center justify-between">
            <span class="mono text-sm font-semibold">{{ run.request_id }}</span>
            <VerdictBadge :verdict="run.verdict" />
          </div>
          <p class="mt-2 text-sm">“{{ run.request }}”</p>
          <p class="mono mt-1 text-[12px] text-ink/55">client: {{ JSON.stringify(run.client_profile) }}</p>
          <div class="mt-3 flex flex-wrap items-center gap-1.5 text-[12px]">
            <template v-for="(node, i) in run.path" :key="node">
              <span v-if="i" class="text-ink/40">→</span>
              <span
                class="mono rounded px-1.5 py-0.5"
                :class="node === 'refuse' ? 'bg-blocked text-white' : node === 'place_order' ? 'bg-released text-white' : 'bg-ink/10 text-ink'"
              >{{ node }}</span>
            </template>
          </div>
          <p class="mono mt-3 text-[12px] text-ink/70">tool call: {{ run.tool_call.tool }}({{ JSON.stringify(run.tool_call.args) }})</p>
          <p v-if="run.regulations_cited.length" class="mt-1 text-[13px]">
            cited: <span class="mono font-semibold">{{ run.regulations_cited.join(', ') }}</span>
            <span class="mono text-ink/55"> ({{ run.violations.join(', ') }})</span>
          </p>
          <pre class="mono mt-2 whitespace-pre-wrap rounded border border-line bg-white p-2 text-ink-900">{{ run.reply }}</pre>
        </div>
      </div>
      <p v-if="result" class="mt-3 text-[12px] text-ink/55">
        {{ result.agent }} · tools executed: {{ result.executed.join(', ') || 'none' }} · rules: {{ result.rule_pack }}
      </p>
    </section>

    <section>
      <h2 class="mb-1 text-xl font-semibold">Adapters for your framework</h2>
      <p class="mb-3 text-[13px] text-ink/60">Every adapter wraps the same verifier. Act only when the result's <code>compliant</code> is true.</p>
      <div class="grid gap-4 md:grid-cols-2">
        <div v-for="a in index.adapters" :key="a.framework" class="card min-w-0">
          <div class="mb-2 flex items-baseline justify-between gap-2">
            <h3 class="text-lg font-semibold">{{ a.framework }}</h3>
            <span class="mono text-[12px] text-ink/55">{{ a.extra }}</span>
          </div>
          <CodeBlock :code="a.code" :label="a.framework === 'HTTP (any language)' ? 'shell' : 'python'" />
        </div>
      </div>
    </section>
  </div>
</template>
