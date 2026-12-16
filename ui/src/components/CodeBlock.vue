<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ code: string; label?: string }>()
const copied = ref(false)

async function copy() {
  try {
    await navigator.clipboard.writeText(props.code)
    copied.value = true
    setTimeout(() => (copied.value = false), 1200)
  } catch {
    /* clipboard unavailable (e.g. not a secure context) */
  }
}
</script>

<template>
  <div class="relative overflow-hidden rounded-md border border-ink/15 bg-ink-900">
    <div class="flex items-center justify-between border-b border-paper/10 px-3 py-1.5">
      <span class="text-[11px] uppercase tracking-wider text-paper/50">{{ label ?? 'code' }}</span>
      <button class="text-[11px] text-paper/60 hover:text-gold" @click="copy">{{ copied ? 'copied' : 'copy' }}</button>
    </div>
    <pre class="mono whitespace-pre-wrap break-words p-3 text-paper/90">{{ code }}</pre>
  </div>
</template>
