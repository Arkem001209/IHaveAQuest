<script setup lang="ts">
import { computed, ref } from 'vue'

import type { Month, Score } from '../api'
import PixelGlyph from '../components/PixelGlyph.vue'
import PixelHero from '../components/PixelHero.vue'
import SignalNotice from '../components/SignalNotice.vue'
import ViewTabs from '../components/ViewTabs.vue'
import { COLOURS } from '../art'
import { load, save } from '../saved'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { monthName, weekday } from '../words'

const store = useQuests()
const session = useSession()

const showLifetime = ref(load<boolean>('show-lifetime') ?? false)
function toggleLifetime() {
  showLifetime.value = !showLifetime.value
  save('show-lifetime', showLifetime.value)
}

const pointsOf = (scores: Score[], id: number) =>
  scores.find((score) => score.user_id === id)?.points ?? 0

const title = computed(() => {
  const month = store.board!.this_month
  const name = monthName(month.month)
  if (month.leader_id) return `${session.nameOf(month.leader_id)} leads ${name}`
  return month.scores.some((score) => score.points)
    ? `${name} is a draw so far`
    : `${name} is wide open`
})

const podium = computed(() => {
  const scores = store.board!.this_month.scores
  const best = Math.max(1, ...scores.map((score) => score.points))
  return session.members.map((member) => {
    const points = pointsOf(scores, member.id)
    return {
      member,
      points,
      height: 116 + Math.round((80 * points) / best),
      leads: store.board!.this_month.leader_id === member.id,
    }
  })
})

const lastDay = computed(() => {
  const { last_day } = store.board!
  if (last_day === store.today) return 'today'
  const daysLeft = Number(last_day.slice(8)) - Number(store.today.slice(8))
  return daysLeft < 7 ? weekday(last_day) : `in ${daysLeft} days`
})

const result = (month: Month) =>
  month.leader_id ? `${session.nameOf(month.leader_id)} won` : 'Draw'

const label = (month: Month) => {
  const name = monthName(month.month)
  const thisYear = month.month.slice(0, 4) === store.today.slice(0, 4)
  return thisYear ? name : `${name.slice(0, 3)} ${month.month.slice(0, 4)}`
}
</script>

<template>
  <main class="scores">
    <header><ViewTabs /></header>
    <SignalNotice />
    <template v-if="store.board">
      <div class="top">
        <h1>{{ title }}</h1>
        <p>2 points on time, 1 if late. Ends {{ lastDay }}.</p>
        <ul class="podium">
          <li v-for="{ member, points, height, leads } in podium" :key="member.id">
            <PixelGlyph v-if="leads" name="crown" :colour="COLOURS.yellow" :size="56" />
            <PixelHero :seat="member.seat" :size="106" />
            <div class="block" :class="`seat-${member.seat}`" :style="{ height: `${height}px` }">
              <strong>{{ points }}</strong>
              <span>{{ member.name }}</span>
            </div>
          </li>
        </ul>
      </div>
      <div class="rest">
        <p class="rule">Quests you do together score for both of you.</p>
        <template v-if="store.board.past_months.length">
          <h2>Past months</h2>
          <ul class="months">
            <li v-for="month in store.board.past_months" :key="month.month">
              <strong>{{ label(month) }}</strong>
              <span class="bar">
                <span
                  v-for="member in session.members"
                  :key="member.id"
                  :class="`seat-${member.seat}`"
                  :style="{ flexGrow: pointsOf(month.scores, member.id) }"
                  >{{ pointsOf(month.scores, member.id) }}</span
                >
              </span>
              <span>{{ result(month) }}</span>
            </li>
          </ul>
        </template>
        <button class="lifetime" :aria-expanded="showLifetime" @click="toggleLifetime">
          <template v-if="showLifetime">
            Lifetime:
            {{
              session.members
                .map((member) => `${member.name} ${pointsOf(store.board!.lifetime, member.id)}`)
                .join(', ')
            }}
          </template>
          <template v-else>Show lifetime total</template>
        </button>
      </div>
    </template>
  </main>
</template>

<style scoped>
.scores {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 480px;
  min-height: 100dvh;
  margin: 0 auto;
}

header {
  padding: var(--top) 14px 12px;
}

.top {
  padding: 8px 14px 0;
}

.top p {
  margin-top: 6px;
  font-weight: 500;
}

h1 {
  font-size: 42px;
  overflow-wrap: anywhere;
}

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

.podium {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 14px;
  min-height: 330px;
  padding-top: 24px;
}

.podium li {
  display: flex;
  flex: 0 1 150px;
  flex-direction: column;
  align-items: center;
  min-width: 0;
}

.block {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 100%;
  margin-top: -4px;
  padding: 8px 4px 0;
  border: var(--line);
  border-bottom: 0;
  font-family: var(--pixel);
  font-size: 28px;
  line-height: 1;
}

.block strong {
  font-size: 80px;
  font-weight: 400;
  line-height: 0.85;
}

.block span {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
}

.seat-1 {
  background: var(--red);
}

.seat-2 {
  background: var(--blue);
  color: var(--white);
}

.rest {
  flex: 1;
  padding: 16px 14px var(--bottom);
  border-top: var(--line);
  background: var(--white);
}

.rule {
  padding-bottom: 10px;
  border-bottom: var(--line);
  font-size: 15px;
  font-weight: 500;
}

h2 {
  margin: 14px 0 4px;
}

.months li {
  display: grid;
  grid-template-columns: 84px minmax(0, 1fr) 72px;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  font-size: 14px;
}

.months strong {
  font-size: 15px;
  font-weight: 600;
}

.bar {
  display: flex;
  border: var(--line);
  font-weight: 600;
  line-height: 24px;
}

.bar span {
  flex-basis: 34px;
  padding: 0 8px;
}

.bar span:last-child {
  text-align: right;
}

.lifetime {
  width: 100%;
  min-height: 50px;
  margin-top: 14px;
  border: var(--line);
  background: var(--white);
  font-family: var(--pixel);
  font-size: 23px;
  cursor: pointer;
}
</style>
