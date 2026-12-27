<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import type { Details } from '../api'
import BackButton from '../components/BackButton.vue'
import PixelGlyph from '../components/PixelGlyph.vue'
import PixelHero from '../components/PixelHero.vue'
import QuestSummary from '../components/QuestSummary.vue'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'
import { useQuest } from '../use-quest'
import { clockTime, dayOfMonth, monthName, placeName, weekday } from '../words'

const { id } = defineProps<{ id: number }>()

const router = useRouter()
const store = useQuests()
const session = useSession()
const { quest } = useQuest(() => id)
const { busy, problem, run } = useMove()

const change = computed(() => quest.value?.change)
const theirs = computed(() => quest.value?.waiting === 'change')
const dueChanges = computed(() =>
  change.value?.fields.some((field) => field === 'due_date' || field === 'due_time'),
)

const calendar = (details: Details) =>
  details.due_date
    ? {
        number: dayOfMonth(details.due_date),
        words: `${weekday(details.due_date)}, ${monthName(details.due_date.slice(0, 7)).slice(0, 3)}`,
        time: details.due_time ? clockTime(details.due_time) : '',
      }
    : { number: '–', words: 'Any time', time: '' }

const days = computed(() => [
  { label: 'Now', ...calendar(quest.value!) },
  { label: 'Asked for', ...calendar(change.value!) },
])

const others = computed(() => {
  const now = quest.value!
  const asked = change.value!
  const rows = [
    { field: 'title', label: 'New title', now: now.title, asked: asked.title },
    {
      field: 'note',
      label: 'New note',
      now: now.note ?? 'No note',
      asked: asked.note ?? 'No note',
    },
    { field: 'place', label: 'New place', now: placeName(now), asked: placeName(asked) },
  ]
  return rows.filter((row) => asked.fields.some((field) => field === row.field))
})

async function answer(reply: 'agree' | 'decline') {
  if (await run(() => store.answerChange(quest.value!, reply))) router.replace('/list')
}
</script>

<template>
  <main class="screen reply">
    <div class="row">
      <BackButton />
      <h1 v-if="theirs">
        {{ session.partner.name }} asked
        {{ change!.kind === 'cancel' ? 'to cancel' : 'for a change' }}
      </h1>
      <h1 v-else>Nothing to answer</h1>
    </div>
    <template v-if="quest && change && theirs">
      <QuestSummary :quest="quest" />
      <section v-if="dueChanges">
        <h2>New due date</h2>
        <div class="row">
          <template v-for="(day, index) in days" :key="day.label">
            <PixelGlyph v-if="index" class="arrow" name="back" />
            <div class="day" :class="{ asked: index }">
              <span>{{ day.label }}</span>
              <strong>{{ day.number }}</strong>
              <span class="words">{{ day.words }}</span>
              <span v-if="day.time" class="words">{{ day.time }}</span>
            </div>
          </template>
        </div>
      </section>
      <section v-for="row in others" :key="row.field">
        <h2>{{ row.label }}</h2>
        <p class="was">Now: {{ row.now }}</p>
        <p class="becomes">{{ row.asked }}</p>
      </section>
      <div v-if="change.reason" class="row reason">
        <PixelHero :seat="session.partner.seat" :size="72" />
        <p>{{ change.reason }}</p>
      </div>
      <div class="grow" />
      <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
      <p class="hint">If you decline, the quest stays as it is and nobody loses points.</p>
      <div class="row">
        <button class="button" :disabled="busy || store.offline" @click="answer('decline')">
          Decline
        </button>
        <button
          class="button yellow wide"
          :disabled="busy || store.offline"
          @click="answer('agree')"
        >
          {{ change.kind === 'cancel' ? 'Agree to cancel' : 'Accept change' }}
        </button>
      </div>
    </template>
  </main>
</template>

<style scoped>
.reply {
  background: var(--sky);
}

h2 {
  margin-bottom: 10px;
}

.day {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  padding: 12px 6px 14px;
  border: var(--line);
  background: var(--white);
  font-size: 15px;
  font-weight: 600;
  text-align: center;
}

.day.asked,
.becomes {
  background: var(--yellow);
}

.day strong {
  font-family: var(--pixel);
  font-size: 74px;
  font-weight: 400;
  line-height: 0.95;
}

.words {
  font-family: var(--pixel);
  font-size: 23px;
  font-weight: 400;
  line-height: 1;
}

.arrow {
  transform: scaleX(-1);
}

.was {
  margin-bottom: 8px;
  overflow-wrap: anywhere;
}

.becomes {
  padding: 12px;
  border: var(--line);
  font-size: 17px;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.reason {
  align-items: flex-end;
}

.reason p {
  flex: 1;
  min-width: 0;
  padding: 14px;
  border: var(--line);
  background: var(--white);
  font-size: 17px;
  line-height: 1.4;
  overflow-wrap: anywhere;
}
</style>
