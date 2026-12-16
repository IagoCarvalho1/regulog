<script setup lang="ts">
import type { ReplayReport } from '../api'

defineProps<{ report: ReplayReport }>()
</script>

<template>
  <div
    class="rounded-md border p-3 text-sm"
    :class="(report.reproduced ?? (report.digests_match && report.verdict_matches)) ? 'border-released/40 bg-released/5' : 'border-blocked/40 bg-blocked/5'"
  >
    <p class="font-semibold">
      {{ (report.reproduced ?? (report.digests_match && report.verdict_matches)) ? 'Reproduced: the same verdict from the stored inputs' : 'NOT reproduced' }}
    </p>
    <ul class="mt-1 text-[13px] text-ink/75">
      <li>Rule-pack SHA-256 matches: {{ report.digests_match ? 'yes' : 'no' }}</li>
      <li>Verdict matches: {{ report.verdict_matches ? 'yes' : 'no' }}</li>
      <li v-if="report.decision_id_matches != null">carveout decision_id reproduced: {{ report.decision_id_matches ? 'yes' : 'no' }}</li>
      <li v-if="report.differences?.length">Differences: {{ report.differences.join(', ') }}</li>
    </ul>
  </div>
</template>
