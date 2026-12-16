<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type SamplesIndex } from './api'
import { go, route, type Page } from './hash'
import VerifyPage from './components/VerifyPage.vue'
import ProofsPage from './components/ProofsPage.vue'
import RulesPage from './components/RulesPage.vue'
import IngestPage from './components/IngestPage.vue'
import AdaptersPage from './components/AdaptersPage.vue'
import ApiPage from './components/ApiPage.vue'

const tabs: { id: Page; label: string }[] = [
  { id: 'verify', label: 'Verify' },
  { id: 'proofs', label: 'Proofs & replay' },
  { id: 'rules', label: 'Rules & retrieval' },
  { id: 'ingest', label: 'Text to rules' },
  { id: 'adapters', label: 'Agent adapters' },
  { id: 'api', label: 'HTTP API' },
]

const index = ref<SamplesIndex | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    index.value = await api.samples()
  } catch (e) {
    error.value = (e as Error).message
  }
})
</script>

<template>
  <div class="min-h-screen">
    <header class="bg-ink text-paper">
      <div class="mx-auto flex max-w-7xl items-center gap-6 px-6 py-3">
        <a href="#verify" class="flex items-center gap-2.5">
          <img src="/mark.svg" alt="" class="h-8 w-8 rounded-md ring-1 ring-paper/40" />
          <span class="font-serif text-2xl font-bold tracking-wide text-paper">regu<span class="text-gold">log</span></span>
        </a>
        <span class="hidden text-sm text-paper/60 md:inline">Compliance checks inside your finance AI agents</span>
        <span class="ml-auto rounded border border-paper/25 px-2 py-0.5 text-xs text-paper/70">local · 127.0.0.1 · offline</span>
      </div>
      <nav class="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4">
        <button
          v-for="t in tabs"
          :key="t.id"
          class="whitespace-nowrap border-b-2 px-3 pb-2.5 pt-1 text-sm transition"
          :class="route.page === t.id ? 'border-gold font-semibold text-paper' : 'border-transparent text-paper/65 hover:text-paper'"
          @click="go(t.id)"
        >{{ t.label }}</button>
      </nav>
    </header>

    <div class="border-b border-gold/40 bg-gold/10">
      <p class="mx-auto max-w-7xl px-6 py-2 text-[13px] text-ink-900">
        <strong class="font-semibold">Example rules are illustrative paraphrases, not legal advice.</strong>
        They were written for this demo and have not been reviewed by a regulator or a compliance professional.
      </p>
    </div>

    <main class="mx-auto max-w-7xl px-6 py-6">
      <p v-if="error" class="card border-blocked/40 text-blocked">
        Could not reach the regulog server: {{ error }}. Is <code>regulog ui</code> running?
      </p>
      <p v-else-if="!index" class="text-ink/60">Loading…</p>
      <template v-else>
        <VerifyPage v-if="route.page === 'verify'" :index="index" />
        <ProofsPage v-else-if="route.page === 'proofs'" />
        <RulesPage v-else-if="route.page === 'rules'" :index="index" />
        <IngestPage v-else-if="route.page === 'ingest'" :llm-available="index.llm_available" />
        <AdaptersPage v-else-if="route.page === 'adapters'" :index="index" />
        <ApiPage v-else />
      </template>
    </main>

    <footer class="border-t border-line">
      <div class="mx-auto flex max-w-7xl flex-wrap gap-x-6 gap-y-1 px-6 py-4 text-xs text-ink/60">
        <span>regulog local console · runs offline, no API keys</span>
        <span>{{ index?.disclaimer }}</span>
        <a class="underline hover:text-ink" href="/docs">OpenAPI docs</a>
        <a class="underline hover:text-ink" href="https://github.com/esploro-group/regulog">GitHub</a>
      </div>
    </footer>
  </div>
</template>
