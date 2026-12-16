<script setup lang="ts">
import { computed } from 'vue'
import type { Verdict } from '../api'

const props = defineProps<{ result: Verdict }>()

const state = computed(() => {
  const c = props.result.engines_consistent
  if (c === null) return { text: 'n/a: one engine ran', cls: 'text-ink/60' }
  return c
    ? { text: 'the engines agree', cls: 'text-released' }
    : { text: 'the engines DISAGREE: refused', cls: 'text-refused font-semibold' }
})
</script>

<template>
  <div>
    <div class="flex flex-wrap gap-2">
      <span v-for="e in result.engines_run" :key="e" class="chip border-ink/25 bg-ink/5 text-ink">{{ e }}</span>
    </div>
    <p class="mt-2 text-sm" :class="state.cls">{{ state.text }}</p>
    <p class="mt-1 text-[12px] text-ink/55">
      A request is released only when every engine that ran finds no violation and they agree.
      With one engine, agreement is not claimed.
    </p>
  </div>
</template>
