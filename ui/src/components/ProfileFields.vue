<script setup lang="ts">
import type { ClientProfile } from '../api'

const profile = defineModel<ClientProfile>({ required: true })
</script>

<template>
  <div class="grid grid-cols-2 gap-3">
    <label class="col-span-2 flex items-center gap-2 text-sm text-ink-900">
      <input v-model="profile.is_retail" type="checkbox" class="h-4 w-4 accent-ink" />
      Retail client (unchecked: professional)
    </label>
    <label class="block">
      <span class="label">Knowledge (1–5)</span>
      <input v-model.number="profile.knowledge_score" type="number" min="1" max="5" class="field mt-1" />
    </label>
    <label class="block">
      <span class="label">Attitude to risk</span>
      <select v-model="profile.risk_tolerance" class="field mt-1">
        <option value="low">low</option>
        <option value="medium">medium</option>
        <option value="high">high</option>
      </select>
    </label>
    <label class="block">
      <span class="label">Age</span>
      <input v-model.number="profile.age" type="number" min="0" max="130" class="field mt-1" />
    </label>
    <label class="block">
      <span class="label">Liquid assets (£)</span>
      <input v-model.number="profile.liquid_assets" type="number" min="0" step="1000" class="field mt-1" />
    </label>
  </div>
</template>
