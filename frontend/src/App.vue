<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { fetchHealth } from './health'

const state = ref<'checking' | 'ready' | 'offline'>('checking')
const version = ref('')

const message = computed(
  () =>
    ({
      checking: 'Finding the quest board…',
      ready: 'The quest board is ready. Quests are coming soon.',
      offline: "Can't reach the quest board.",
    })[state.value],
)

async function check() {
  state.value = 'checking'
  try {
    version.value = (await fetchHealth()).version
    state.value = 'ready'
  } catch {
    state.value = 'offline'
  }
}

onMounted(check)
</script>

<template>
  <main>
    <img src="/icon.svg" alt="" width="96" height="96" />
    <h1>I Have a Quest</h1>
    <p role="status">{{ message }}</p>
    <button v-if="state === 'offline'" type="button" @click="check">Try again</button>
    <small v-if="state === 'ready'">Version {{ version.slice(0, 7) }}</small>
  </main>
</template>

<style scoped>
main {
  box-sizing: border-box;
  min-height: 100dvh;
  padding: 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  text-align: center;
}

h1,
p {
  margin: 0;
}

button {
  min-height: 44px;
  padding: 0 20px;
  border: 0;
  border-radius: 8px;
  background: #ffc857;
  color: #2b2350;
  font: inherit;
  font-weight: 600;
}

small {
  color: #c9bfe6;
}
</style>
