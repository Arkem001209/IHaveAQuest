<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import type { Quest } from '../api'
import BackButton from '../components/BackButton.vue'
import QuestScene from '../components/QuestScene.vue'
import SignalNotice from '../components/SignalNotice.vue'
import WhoTag from '../components/WhoTag.vue'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'
import { useQuest } from '../use-quest'
import { badge, dayName, dueText, eventText, placeName, pointsText, today } from '../words'

const { id } = defineProps<{ id: number }>()

const router = useRouter()
const store = useQuests()
const session = useSession()
const { quest, history, missing } = useQuest(() => id)
const { busy, problem, run } = useMove()

const off = computed(() => busy.value || store.offline)
const can = computed(() => new Set(quest.value?.actions))
const partner = computed(() => session.partner.name)

const due = computed(() => {
  const { status, points, late } = quest.value!
  const when = dueText(quest.value!, store.today, late)
  const text = when.charAt(0).toUpperCase() + when.slice(1)
  if (status === 'done') return `${text}, scored ${pointsText(points)}`
  return ['open', 'active'].includes(status) ? `${text}, for ${pointsText(points)}` : text
})

const dayOf = (moment: string) => dayName(today(session.timeZone, new Date(moment)), store.today)

async function move(path: string, then?: string) {
  if ((await run(() => store.act(quest.value!, path))) && then) router.push(then)
}

const hint = computed(() => {
  if (can.value.has('hand_back')) {
    return `${partner.value} has to agree to a change. Handing it back costs no points.`
  }
  if (can.value.has('ask_change')) return `${partner.value} has to agree to a change.`
  if (can.value.has('undo')) return 'You can undo this until a heart arrives.'
  return ''
})

/** Why it came back, so the asker needn't look for it. */
const refusal = computed(() => {
  if (quest.value?.status !== 'declined') return undefined
  return history.value.filter(({ action }) => action === 'decline' || action === 'hand_back').at(-1)
})

const changeText = (change: NonNullable<Quest['change']>) => {
  const who = change.asked_by_id === session.user.id ? 'You' : partner.value
  return `${who} asked to ${change.kind === 'cancel' ? 'cancel this' : 'change this'}`
}
</script>

<template>
  <main class="quest">
    <div class="picture"><QuestScene v-if="quest" :title="quest.title" /></div>
    <div class="back"><BackButton /></div>
    <SignalNotice />
    <div v-if="missing" class="details"><h1>That quest isn't here</h1></div>
    <div v-else-if="quest" class="details">
      <div class="row tags">
        <WhoTag :quest="quest" />
        <span class="state">{{ badge(quest, session.user.id, partner) }}</span>
      </div>
      <h1>{{ quest.title }}</h1>
      <dl>
        <div>
          <dt>Due</dt>
          <dd>{{ due }}</dd>
        </div>
        <div>
          <dt>Where</dt>
          <dd>
            {{ placeName(quest) }}
            <RouterLink
              v-if="quest.place && ['open', 'active'].includes(quest.status)"
              :to="`/?quest=${quest.id}`"
              >See it on the map</RouterLink
            >
          </dd>
        </div>
        <div>
          <dt>From</dt>
          <dd>{{ session.nameOf(quest.asker_id) }}</dd>
        </div>
        <div v-if="quest.note">
          <dt>Note</dt>
          <dd class="note">{{ quest.note }}</dd>
        </div>
      </dl>

      <div v-if="refusal?.reason" class="panel waiting">
        <strong>{{ eventText(refusal, session.nameOf(refusal.actor_id)) }}</strong>
        <p>“{{ refusal.reason }}”</p>
      </div>
      <div v-if="quest.change" class="panel waiting">
        <strong>{{ changeText(quest.change) }}</strong>
        <p v-if="quest.change.reason">“{{ quest.change.reason }}”</p>
        <RouterLink
          v-if="can.has('agree_change')"
          class="button small yellow"
          :to="`/quests/${id}/reply`"
          >Reply</RouterLink
        >
        <button
          v-if="can.has('withdraw_change')"
          class="button small"
          :disabled="off"
          @click="run(() => store.answerChange(quest!, 'withdraw'))"
        >
          Take it back
        </button>
      </div>

      <details v-if="history.length">
        <summary>What's happened</summary>
        <ol>
          <li v-for="event in history" :key="event.created_at">
            {{ eventText(event, session.nameOf(event.actor_id)) }}, {{ dayOf(event.created_at) }}
            <q v-if="event.reason">{{ event.reason }}</q>
          </li>
        </ol>
      </details>

      <div class="grow" />
      <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
      <p v-if="hint" class="small-hint">{{ hint }}</p>

      <div v-if="can.has('accept')" class="row">
        <RouterLink class="button" :to="`/quests/${id}/decline`">Decline</RouterLink>
        <button class="button yellow wide" :disabled="off" @click="move('accept')">Accept</button>
      </div>
      <div v-if="can.has('edit')" class="row">
        <button class="button" :disabled="off" @click="move('cancel')">Cancel quest</button>
        <RouterLink class="button yellow" :to="`/quests/${id}/edit`">Edit</RouterLink>
      </div>
      <div v-if="can.has('ask_change') || can.has('hand_back')" class="row">
        <RouterLink v-if="can.has('ask_change')" class="button" :to="`/quests/${id}/change`">
          {{ can.has('ask_cancel') ? 'Change or cancel' : 'Ask to change' }}
        </RouterLink>
        <RouterLink v-if="can.has('hand_back')" class="button" :to="`/quests/${id}/hand-back`">
          Hand back
        </RouterLink>
      </div>
      <button
        v-if="can.has('done')"
        class="button red"
        :disabled="off"
        @click="move('done', `/quests/${id}/done`)"
      >
        Mark done
      </button>
      <div v-if="can.has('undo') || can.has('ask_again')" class="row">
        <button v-if="can.has('undo')" class="button" :disabled="off" @click="move('undo')">
          Undo done
        </button>
        <RouterLink v-if="can.has('ask_again')" class="button" :to="`/new?again=${id}`">
          Ask again
        </RouterLink>
      </div>
      <RouterLink v-if="can.has('heart')" class="button yellow" :to="`/quests/${id}/thanks`">
        Say thank you
      </RouterLink>
    </div>
  </main>
</template>

<style scoped>
.quest {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 480px;
  min-height: 100dvh;
  margin: 0 auto;
  background: var(--white);
}

.picture {
  flex: none;
  height: calc(240px + env(safe-area-inset-top));
  border-bottom: var(--line);
}

.back {
  position: absolute;
  top: var(--top);
  left: 14px;
}

.details {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 10px;
  padding: 18px 14px var(--bottom);
}

.tags {
  justify-content: space-between;
}

.state {
  font-size: 14px;
  font-weight: 600;
}

h1 {
  font-size: 42px;
  overflow-wrap: anywhere;
}

dl {
  margin: 0;
}

dl div {
  display: flex;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 3px solid #f3d3db;
  line-height: 1.35;
}

dt {
  flex: none;
  width: 64px;
  font-weight: 600;
}

dd {
  flex: 1;
  min-width: 0;
  margin: 0;
  overflow-wrap: anywhere;
}

dd a {
  display: block;
  margin-top: 4px;
  font-size: 14px;
}

.note {
  white-space: pre-line;
}

.waiting {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  padding: 12px;
  background: var(--butter);
  line-height: 1.35;
}

.waiting strong {
  font-weight: 600;
}

summary {
  min-height: 32px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

ol {
  margin: 0;
  padding-left: 20px;
  font-size: 15px;
  line-height: 1.6;
}

q {
  display: block;
}

.small-hint {
  font-size: 14px;
  line-height: 1.4;
}

.details > .button {
  flex: none;
}

.row > .button {
  font-size: 22px;
}
</style>
