<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ verdict: string; large?: boolean }>()

const styles: Record<string, string> = {
  released: 'bg-released text-white',
  blocked: 'bg-blocked text-white',
  escalated: 'bg-escalated text-white',
  refused: 'bg-refused text-white',
}
const cls = computed(() => styles[props.verdict] ?? 'bg-ink text-paper')
</script>

<template>
  <span
    class="inline-flex items-center rounded font-semibold uppercase tracking-wider"
    :class="[cls, large ? 'px-3 py-1 text-lg' : 'px-1.5 py-0.5 text-[11px]']"
  >{{ verdict }}</span>
</template>
