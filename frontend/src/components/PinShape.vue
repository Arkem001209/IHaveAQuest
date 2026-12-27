<script setup lang="ts">
import type { Quest } from '../api'
import QuestIcon from './QuestIcon.vue'

defineProps<{ quests: Quest[]; fresh?: boolean }>()
</script>

<template>
  <span class="pin">
    <QuestIcon v-if="quests.length === 1" :quest="quests[0]!" :size="48" />
    <span v-else class="count"
      ><span>{{ quests.length }}</span></span
    >
    <svg aria-hidden="true" width="18" height="12" viewBox="0 0 6 4" shape-rendering="crispEdges">
      <path d="M0 0h6v1H5v1H4v1H2V2H1V1H0z" fill="var(--ink)" />
      <path d="M1 0h4v1H4v1H2V1H1z" fill="var(--white)" />
    </svg>
    <span v-if="fresh" class="dot" />
  </span>
</template>

<style scoped>
.pin {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 48px;
}

.pin > svg {
  margin-top: -3px;
}

.count {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border: var(--line);
  background: linear-gradient(135deg, var(--red) 50%, var(--blue) 50%);
}

.count span {
  padding: 0 8px 2px;
  background: var(--white);
  font-family: var(--pixel);
  font-size: 28px;
  line-height: 28px;
}

.dot {
  position: absolute;
  top: -9px;
  right: -9px;
  width: 18px;
  height: 18px;
  border: var(--line);
  background: var(--yellow);
}
</style>
