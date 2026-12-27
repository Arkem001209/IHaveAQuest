<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import PixelHero from '../components/PixelHero.vue'
import QuestScene from '../components/QuestScene.vue'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'
import { useQuest } from '../use-quest'
import { pointsText } from '../words'

const { id } = defineProps<{ id: number }>()

const router = useRouter()
const store = useQuests()
const session = useSession()
const { quest } = useQuest(() => id)
const { busy, problem, run } = useMove()

const scores = computed(() => store.board?.this_month.scores ?? [])
const standing = computed(() => {
  const leader = store.board?.this_month.leader_id
  if (!leader) return "It's a draw"
  return leader === session.user.id ? "You're in the lead" : `${session.partner.name} leads`
})

async function undo() {
  if (await run(() => store.act(quest.value!, 'undo'))) router.replace(`/quests/${id}`)
}
</script>

<template>
  <main v-if="quest" class="done">
    <div class="top">
      <div class="card">
        <div class="picture">
          <QuestScene :title="quest.title" />
          <div class="heroes">
            <PixelHero :seat="1" :size="52" /><PixelHero :seat="2" :size="52" />
          </div>
        </div>
        <h1>Quest complete!</h1>
        <p class="title">{{ quest.title }}</p>
        <p v-if="quest.status === 'done'">
          Done {{ quest.points === 2 ? 'on time' : 'late' }}, so that's {{ pointsText(quest.points)
          }}{{ quest.together ? ' each' : '' }}.
        </p>
      </div>
    </div>
    <div class="bottom">
      <template v-if="scores.length">
        <h2>{{ standing }}</h2>
        <div class="row">
          <div
            v-for="member in session.members"
            :key="member.id"
            class="score"
            :class="`seat-${member.seat}`"
          >
            <PixelHero :seat="member.seat" :size="40" />
            <span class="visually-hidden">{{ member.name }}</span>
            {{ scores.find((score) => score.user_id === member.id)?.points ?? 0 }}
          </div>
        </div>
      </template>
      <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
      <p v-if="quest.actions.includes('undo')">
        You can undo this until {{ session.partner.name }} sends a heart.
      </p>
      <div class="row">
        <button
          v-if="quest.actions.includes('undo')"
          class="button undo"
          :disabled="busy || store.offline"
          @click="undo"
        >
          Undo
        </button>
        <RouterLink class="button yellow" to="/">Back to the map</RouterLink>
      </div>
    </div>
  </main>
</template>

<style scoped>
.done {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 480px;
  min-height: 100dvh;
  margin: 0 auto;
}

.top {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: var(--top) 24px 28px;
}

.card {
  width: 100%;
  max-width: 320px;
  padding: 12px;
  border: var(--line);
  background: var(--yellow);
  box-shadow: 0 7px 0 var(--ink);
}

.picture {
  position: relative;
  height: 196px;
  border: var(--line);
  overflow: hidden;
}

.heroes {
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  display: flex;
  justify-content: center;
  gap: 24px;
}

h1 {
  margin: 14px 0 8px;
  font-size: 44px;
}

.title {
  margin-bottom: 6px;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.bottom {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 18px 14px var(--bottom);
  border-top: var(--line);
  background: var(--white);
}

.score {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 6px 8px;
  border: var(--line);
  font-family: var(--pixel);
  font-size: 46px;
  line-height: 0.9;
}

.seat-1 {
  background: var(--red);
}

.seat-2 {
  background: var(--blue);
  color: var(--white);
}

.undo {
  flex: none;
}
</style>
