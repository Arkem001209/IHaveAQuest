<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import type { Quest } from '../api'
import { questLink } from '../router-links'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'
import QuestSummary from './QuestSummary.vue'

const { quest } = defineProps<{ quest: Quest; position?: number; total?: number }>()
const emit = defineEmits<{ next: [] }>()

const router = useRouter()
const store = useQuests()
const session = useSession()
const { busy, problem, run } = useMove()

const note = computed(() => {
  const partner = session.partner.name
  if (quest.waiting === 'answer') return quest.together ? `${partner} is in. Are you?` : ''
  if (quest.waiting === 'change') return `${partner} asked for a change`
  if (quest.waiting === 'heart') return 'It’s done'
  if (quest.change) return 'Your change is waiting'
  if (quest.actions.includes('done')) return ''
  if (quest.status === 'active') return `${partner} is on it`
  return quest.seen ? `${partner} has opened it` : 'Not opened yet'
})
const off = computed(() => busy.value || store.offline)

async function finish() {
  if (await run(() => store.act(quest, 'done'))) router.push(`/quests/${quest.id}/done`)
}
</script>

<template>
  <QuestSummary :quest="quest">
    <p v-if="note" class="note">{{ note }}</p>
    <div class="moves">
      <template v-if="quest.waiting === 'answer'">
        <button
          class="button small yellow"
          :disabled="off"
          @click="run(() => store.act(quest, 'accept'))"
        >
          Accept
        </button>
        <RouterLink class="button small" :to="`/quests/${quest.id}/decline`">Decline</RouterLink>
      </template>
      <RouterLink v-else-if="quest.waiting" class="button small yellow" :to="questLink(quest)">
        {{ quest.waiting === 'change' ? 'Reply' : 'Say thanks' }}
      </RouterLink>
      <button
        v-else-if="quest.actions.includes('done')"
        class="button small red"
        :disabled="off"
        @click="finish"
      >
        Mark done
      </button>
      <RouterLink class="button small plain" :to="`/quests/${quest.id}`">Details</RouterLink>
      <button v-if="total && total > 1" class="button small plain" @click="emit('next')">
        {{ position }} of {{ total }}, next
      </button>
    </div>
    <p v-if="problem" role="alert" class="note">{{ problem }}</p>
  </QuestSummary>
</template>

<style scoped>
.moves {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.note {
  font-size: 14px;
  font-weight: 500;
}
</style>
