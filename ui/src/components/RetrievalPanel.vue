<script setup lang="ts">
import type { Retrieval } from '../api'

defineProps<{ retrieval: Retrieval }>()
</script>

<template>
  <div>
    <p class="text-[12px] text-ink/55">{{ retrieval.method }} · top {{ retrieval.top_k }} for “{{ retrieval.query }}”</p>
    <table class="mt-2 w-full text-sm">
      <thead>
        <tr class="text-left">
          <th class="label py-1 pr-3">Retrieved</th><th class="label py-1 pr-3">Score</th><th class="label py-1">Why</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="h in retrieval.retrieved" :key="h.id" class="border-t border-line align-top">
          <td class="mono py-1.5 pr-3 text-ink">{{ h.id }}</td>
          <td class="mono py-1.5 pr-3">{{ h.score.toFixed(2) }}</td>
          <td class="py-1.5 text-[13px] text-ink/75">{{ h.why }}</td>
        </tr>
      </tbody>
    </table>
    <p class="mt-3 text-[13px] text-ink/70">
      <span class="label">Not retrieved</span>
      <span class="mono ml-2">{{ retrieval.not_retrieved.join(', ') || 'none' }}</span>
    </p>
  </div>
</template>
