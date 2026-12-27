<script setup lang="ts">
import type { Quest } from '../api'
import { useQuests } from '../stores/quests'
import { whereAndWhen } from '../words'
import QuestScene from './QuestScene.vue'
import WhoTag from './WhoTag.vue'

defineProps<{ quest: Quest }>()

const store = useQuests()
</script>

<template>
  <article class="panel summary">
    <div class="picture"><QuestScene :title="quest.title" /></div>
    <div class="words">
      <WhoTag :quest="quest" />
      <h2>{{ quest.title }}</h2>
      <p>{{ whereAndWhen(quest, store.today) }}</p>
      <slot />
    </div>
  </article>
</template>

<style scoped>
.summary {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px;
}

.picture {
  flex: none;
  align-self: stretch;
  width: 112px;
  min-height: 88px;
  border: var(--line);
  overflow: hidden;
}

.words {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: flex-start;
  gap: 7px;
  min-width: 0;
  overflow-wrap: anywhere;
}

p {
  font-size: 14px;
}
</style>
