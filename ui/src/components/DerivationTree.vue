<script setup lang="ts">
import type { DerivationStep } from '../api'

defineProps<{ steps: DerivationStep[] }>()
</script>

<template>
  <p v-if="!steps.length" class="text-sm text-ink/60">No rule fired, so nothing was derived.</p>
  <ul v-else class="space-y-3">
    <li v-for="(s, i) in steps" :key="i" class="rounded-md border border-line bg-paper p-3">
      <div class="mono flex flex-wrap items-baseline gap-x-2">
        <span class="font-semibold text-blocked">{{ s.derived }}</span>
        <span class="text-ink/50">⟸</span>
        <span class="text-ink">{{ s.regulation_ids.join(', ') || 'rule' }}</span>
      </div>
      <ul v-if="s.premises?.length" class="mono mt-2 border-l-2 border-gold/60 pl-3 text-ink/80">
        <li v-for="p in s.premises" :key="p">├ {{ p }}</li>
      </ul>
      <div class="mono mt-2 text-ink/55">rule: {{ s.rule }}</div>
      <div v-if="Object.keys(s.substitution).length" class="mono text-ink/55">
        substitution: {{ Object.entries(s.substitution).map(([k, v]) => `${k} = ${v}`).join(', ') }}
      </div>
    </li>
  </ul>
</template>
