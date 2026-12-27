<script setup lang="ts">
import { computed } from 'vue'

import type { Quest } from '../api'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { badge, dayName, placeName, today, whereAndWhen } from '../words'
import { questLink } from '../router-links'
import QuestIcon from './QuestIcon.vue'

const { quest } = defineProps<{ quest: Quest }>()

const store = useQuests()
const session = useSession()

const label = computed(() => badge(quest, session.user.id, session.partner.name))
const finished = computed(() => !['open', 'active'].includes(quest.status))
const place = computed(() => {
  if (!finished.value) return whereAndWhen(quest, store.today)
  if (!quest.done_at) return placeName(quest)
  const day = dayName(today(session.timeZone, new Date(quest.done_at)), store.today)
  return `${placeName(quest)}, done ${day}`
})
const tone = computed(() => {
  if (quest.waiting || label.value === 'Not opened') return 'loud'
  return label.value === 'Late' ? 'dark' : 'quiet'
})
</script>

<template>
  <RouterLink :to="questLink(quest)" class="quest">
    <QuestIcon :quest="quest" />
    <span class="words">
      <strong>{{ quest.title }}</strong>
      <span>{{ place }}</span>
    </span>
    <span class="badge" :class="tone">{{ label }}</span>
  </RouterLink>
</template>

<style scoped>
.quest {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 58px;
  padding: 5px 0;
  text-decoration: none;
}

.words {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  font-size: 14px;
  overflow-wrap: anywhere;
}

strong {
  font-size: 16px;
  font-weight: 600;
  line-height: 1.2;
}

.badge {
  flex: none;
  padding: 4px 8px;
  font-size: 13px;
  font-weight: 600;
}

.loud {
  background: var(--yellow);
}

.quiet {
  background: var(--rose);
}

.dark {
  background: var(--ink);
  color: var(--white);
}
</style>
