<script setup lang="ts">
import type { Scenario } from '../api'
import VerdictBadge from './VerdictBadge.vue'

defineProps<{ scenarios: Scenario[]; selected: string | null }>()
defineEmits<{ select: [id: string] }>()
</script>

<template>
  <div class="grid gap-2">
    <button
      v-for="s in scenarios"
      :key="s.id"
      class="group rounded-md border bg-white px-3 py-2 text-left transition hover:border-gold"
      :class="selected === s.id ? 'border-gold ring-2 ring-gold/25' : 'border-line'"
      @click="$emit('select', s.id)"
    >
      <div class="flex items-center justify-between gap-2">
        <span class="text-sm font-medium text-ink">{{ s.title }}</span>
        <VerdictBadge :verdict="s.expect" />
      </div>
      <div class="mt-1 flex flex-wrap gap-1">
        <span class="chip border-ink/15 text-ink/60">{{ s.pack_id }}</span>
        <span v-for="t in s.tags" :key="t" class="chip border-gold/40 text-gold-600">{{ t }}</span>
      </div>
    </button>
  </div>
</template>
