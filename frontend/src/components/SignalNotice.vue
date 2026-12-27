<script setup lang="ts">
import { computed } from 'vue'

import { useQuests } from '../stores/quests'

const store = useQuests()

const time = computed(() => {
  const at = store.loadedAt
  if (!at) return ''
  const sameDay = at.toDateString() === new Date().toDateString()
  return at.toLocaleString('en-AU', {
    hour: 'numeric',
    minute: '2-digit',
    ...(sameDay ? {} : { day: 'numeric', month: 'long' }),
  })
})
</script>

<template>
  <p v-if="store.offline" role="status" class="notice">
    <strong>No signal.</strong>
    <template v-if="time"> These are your quests from {{ time }}.</template>
    <button type="button" @click="store.refresh()">Try again</button>
  </p>
  <p v-else-if="store.slow" role="status" class="notice">
    Waking the server up. It can take a minute.
  </p>
</template>

<style scoped>
.notice {
  padding: 10px 14px;
  background: var(--ink);
  color: var(--white);
  font-size: 15px;
  line-height: 1.35;
}

strong {
  font-weight: 600;
}

button {
  min-height: 32px;
  margin-left: 6px;
  padding: 0;
  border: 0;
  background: none;
  text-decoration: underline;
  cursor: pointer;
}
</style>
