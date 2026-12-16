<script setup lang="ts">
defineProps<{ title: string; hint?: string }>()
</script>

<template>
  <div class="mb-3">
    <h3 class="text-lg font-semibold">{{ title }}</h3>
    <p v-if="hint" class="text-[13px] text-ink/60">{{ hint }}</p>
  </div>
</template>
