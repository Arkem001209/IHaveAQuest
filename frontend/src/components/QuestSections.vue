<script setup lang="ts">
import { computed } from 'vue'

import type { Quest } from '../api'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import QuestRow from './QuestRow.vue'

const store = useQuests()
const session = useSession()

const sections = computed(() => {
  const mine = session.user.id
  const rest = store.current.filter((quest) => !quest.waiting)
  const all: { title: string; quests: Quest[] }[] = [
    { title: 'Waiting for you', quests: store.waiting },
    {
      title: `For ${session.user.name}`,
      quests: rest.filter((quest) => !quest.together && quest.asker_id !== mine),
    },
    {
      title: `For ${session.partner.name}`,
      quests: rest.filter((quest) => !quest.together && quest.asker_id === mine),
    },
    { title: 'For both of you', quests: rest.filter((quest) => quest.together) },
  ]
  return all.filter((section) => section.quests.length)
})

const lastTouched = (quest: Quest) => quest.done_at ?? quest.created_at
const history = computed(() =>
  store.quests
    .filter((quest) => !['open', 'active'].includes(quest.status) && !quest.waiting)
    .sort((a, b) => lastTouched(b).localeCompare(lastTouched(a))),
)
</script>

<template>
  <div>
    <section
      v-for="section in sections"
      :key="section.title"
      :class="{ waiting: section.title === 'Waiting for you' }"
    >
      <h2>{{ section.title }}</h2>
      <QuestRow v-for="quest in section.quests" :key="quest.id" :quest="quest" />
    </section>
    <section v-if="!sections.length && store.loadedAt">
      <h2>No quests right now</h2>
      <p class="empty">Ask for one and it shows up here and on the map.</p>
    </section>
    <details v-if="history.length">
      <summary>History ({{ history.length }})</summary>
      <QuestRow v-for="quest in history" :key="quest.id" :quest="quest" />
    </details>
  </div>
</template>

<style scoped>
section,
details {
  padding: 12px 14px 8px;
  border-bottom: var(--line);
  background: var(--white);
}

section:nth-of-type(odd):not(.waiting) {
  background: var(--blush);
}

.waiting {
  background: var(--butter);
}

h2,
summary {
  margin-bottom: 2px;
  font-family: var(--pixel);
  font-size: 25px;
}

summary {
  min-height: 40px;
  cursor: pointer;
}

.empty {
  padding: 8px 0 10px;
  font-size: 15px;
  line-height: 1.4;
}
</style>
