<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useTemplateRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import type { Point, Quest } from '../api'
import { COLOURS } from '../art'
import MapSpot from '../components/MapSpot.vue'
import PinShape from '../components/PinShape.vue'
import PixelGlyph from '../components/PixelGlyph.vue'
import PixelHero from '../components/PixelHero.vue'
import QuestCard from '../components/QuestCard.vue'
import QuestScene from '../components/QuestScene.vue'
import QuestSections from '../components/QuestSections.vue'
import SignalNotice from '../components/SignalNotice.vue'
import TownMap from '../components/TownMap.vue'
import ViewTabs from '../components/ViewTabs.vue'
import { load, save } from '../saved'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { monthName } from '../words'

interface Spot {
  key: string
  point: Point
  quests: Quest[]
}

const store = useQuests()
const session = useSession()
const route = useRoute()
const router = useRouter()
const town = useTemplateRef('town')

function group(quests: Quest[]): Spot[] {
  const spots = new Map<string, Spot>()
  for (const quest of quests) {
    if (!quest.place) continue
    const { latitude, longitude } = quest.place
    const key = `${latitude.toFixed(5)},${longitude.toFixed(5)}`
    const spot = spots.get(key) ?? { key, point: quest.place, quests: [] }
    spot.quests.push(quest)
    spots.set(key, spot)
  }
  return [...spots.values()]
}

const pins = computed(() => group(store.current))

// Pins

const chosen = ref<{ key: string; id: number } | null>(null)
const spot = computed(() => pins.value.find((pin) => pin.key === chosen.value?.key))
const quest = computed(
  () => spot.value?.quests.find((one) => one.id === chosen.value?.id) ?? spot.value?.quests[0],
)

function choose(pin: Spot) {
  blocked.value = ''
  const first = pin.quests.find((one) => one.waiting) ?? pin.quests[0]!
  chosen.value = { key: pin.key, id: first.id }
  // The card covers the bottom of the map, so keep the pin above it.
  town.value?.goTo(pin.point, [0, -60])
}

function next() {
  const quests = spot.value!.quests
  const index = quests.indexOf(quest.value!)
  chosen.value = { key: spot.value!.key, id: quests[(index + 1) % quests.length]!.id }
}

function pinLabel(pin: Spot) {
  if (pin.quests.length > 1)
    return `${pin.quests.length} quests at ${pin.quests[0]!.place!.name ?? 'one place'}`
  const [only] = pin.quests
  if (only!.together) return `${only!.title}, for both of you`
  const doer = only!.asker_id === session.user.id ? session.partner : session.user
  return `${only!.title}, for ${doer.name}`
}

// Stickers

const showStickers = ref(load<boolean>('show-stickers') ?? true)
function toggleStickers() {
  showStickers.value = !showStickers.value
  save('show-stickers', showStickers.value)
}

const stickers = computed(() => {
  if (!showStickers.value) return []
  const done = store.quests
    .filter((one) => one.status === 'done')
    .sort((a, b) => a.done_at!.localeCompare(b.done_at!))
  // A favourite place would vanish under its stickers, so only the latest few show.
  return group(done).flatMap(({ quests, point }) =>
    quests.slice(-3).map((one, index) => ({ quest: one, point, index })),
  )
})

// My own position, which never leaves this phone

const me = ref<Point | null>(null)
const locating = ref(false)
const blocked = ref<'' | 'blocked' | 'lost'>('')
let watcher: number | null = null

function stopLocating() {
  if (watcher !== null) navigator.geolocation.clearWatch(watcher)
  watcher = null
  locating.value = false
  me.value = null
}

function toggleLocation() {
  blocked.value = ''
  if (locating.value) return stopLocating()
  if (!navigator.geolocation) {
    blocked.value = 'blocked'
    return
  }
  locating.value = true
  watcher = navigator.geolocation.watchPosition(
    ({ coords }) => {
      const first = me.value === null
      blocked.value = ''
      me.value = { latitude: coords.latitude, longitude: coords.longitude }
      if (first) town.value?.goTo(me.value)
    },
    (error) => {
      // A moment underground is no reason to give up on a position we had.
      if (error.code !== error.PERMISSION_DENIED && me.value) return
      chosen.value = null
      blocked.value = error.code === error.PERMISSION_DENIED ? 'blocked' : 'lost'
      stopLocating()
    },
    { enableHighAccuracy: true, timeout: 15_000, maximumAge: 10_000 },
  )
}
onBeforeUnmount(stopLocating)

// "See it on the map" from a quest's details

watch(
  () => [route.query.quest, store.quests.length] as const,
  ([id]) => {
    const pin = id && pins.value.find((one) => one.quests.some((other) => other.id === Number(id)))
    if (!pin) return
    chosen.value = { key: pin.key, id: Number(id) }
    router.replace('/')
  },
  { immediate: true },
)
const startAt = spot.value?.point

const scores = computed(() => {
  const board = store.board
  if (!board) return []
  return session.members.map((member) => ({
    member,
    points: board.this_month.scores.find((score) => score.user_id === member.id)?.points ?? 0,
  }))
})
</script>

<template>
  <main class="map-screen">
    <h1 class="visually-hidden">Quest map</h1>
    <aside>
      <h2 class="app-name">I Have a Quest</h2>
      <SignalNotice />
      <QuestSections class="grow" />
      <RouterLink v-if="store.board" to="/scores" class="score">
        <h2>{{ monthName(store.board.this_month.month) }} scores</h2>
        <span class="duel">
          <span
            v-for="{ member, points } in scores"
            :key="member.id"
            :class="`seat-${member.seat}`"
            :style="{ flexGrow: points }"
          >
            <PixelHero :seat="member.seat" :size="28" />
            <span class="visually-hidden">{{ member.name }}</span> {{ points }}
          </span>
        </span>
      </RouterLink>
    </aside>

    <TownMap
      ref="town"
      class="town"
      :show="pins.map((pin) => pin.point)"
      :centre="startAt"
      @tap="chosen = null"
    >
      <MapSpot
        v-for="sticker in stickers"
        :key="`sticker-${sticker.quest.id}`"
        :point="sticker.point"
        anchor="top"
      >
        <RouterLink
          :to="`/quests/${sticker.quest.id}`"
          class="sticker"
          :aria-label="`${sticker.quest.title}, done`"
          :style="{
            rotate: `${((sticker.quest.id * 5) % 13) - 6}deg`,
            translate: `${sticker.index * 10}px ${sticker.index * 8}px`,
          }"
        >
          <QuestScene :title="sticker.quest.title" />
        </RouterLink>
      </MapSpot>

      <MapSpot v-if="me" :point="me" anchor="center" :layer="2">
        <div class="me" role="img" aria-label="You are here">
          <PixelHero :seat="session.user.seat" />
        </div>
      </MapSpot>

      <MapSpot
        v-for="pin in pins"
        :key="pin.key"
        :point="pin.point"
        :layer="pin.key === spot?.key ? 5 : 3"
      >
        <button
          class="pin"
          :class="{ chosen: pin.key === spot?.key }"
          :aria-label="pinLabel(pin)"
          :aria-pressed="pin.key === spot?.key"
          @click.stop="choose(pin)"
        >
          <PinShape :quests="pin.quests" :fresh="pin.quests.some((one) => one.waiting)" />
        </button>
      </MapSpot>

      <div class="top">
        <ViewTabs />
        <SignalNotice />
        <RouterLink v-if="session.me?.invite_code" class="bar coral" to="/invite">
          Invite your partner
        </RouterLink>
        <RouterLink v-if="store.waiting.length" class="bar" to="/list">
          Waiting for you <span>{{ store.waiting.length }}</span>
        </RouterLink>
      </div>

      <div class="bottom">
        <div class="tools">
          <button
            :class="{ on: showStickers }"
            aria-label="Show finished quests"
            :aria-pressed="showStickers"
            @click="toggleStickers"
          >
            <PixelGlyph name="stickers" />
          </button>
          <button
            :class="{ on: locating }"
            aria-label="Show my location"
            :aria-pressed="locating"
            @click="toggleLocation"
          >
            <PixelGlyph name="locate" />
          </button>
        </div>
        <QuestCard
          v-if="quest && spot"
          :key="quest.id"
          :quest="quest"
          :position="spot.quests.indexOf(quest) + 1"
          :total="spot.quests.length"
          @next="next"
        />
        <div v-else-if="blocked" role="status" class="panel blocked">
          <PixelGlyph name="locate" :size="60" :colour="COLOURS.red" />
          <div>
            <h2>
              {{
                blocked === 'blocked'
                  ? 'Your phone is blocking location'
                  : "Can't find you right now"
              }}
            </h2>
            <p>
              The map still works without it.
              <template v-if="blocked === 'blocked'">
                To turn it on, check Location Services in Settings.
              </template>
            </p>
          </div>
        </div>
        <button v-if="blocked" class="button yellow" @click="blocked = ''">OK</button>
        <button v-else-if="store.offline" class="button" disabled>Back when you have signal</button>
        <RouterLink v-else class="button yellow ask" to="/new">Ask for a quest</RouterLink>
      </div>
    </TownMap>
  </main>
</template>

<style scoped>
.map-screen {
  display: flex;
  height: 100dvh;
}

aside {
  display: none;
}

.town {
  flex: 1;
  min-width: 0;
}

.town :deep(.credit) {
  bottom: calc(76px + env(safe-area-inset-bottom));
  /* Leaves room for the two buttons beside it. */
  max-width: calc(100% - 144px);
}

.town:has(.panel) :deep(.credit) {
  top: calc(140px + env(safe-area-inset-top));
  bottom: auto;
  max-width: calc(100% - 28px);
}

.top,
.bottom {
  position: absolute;
  z-index: 10;
  right: 14px;
  left: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  /* Taps between the controls reach the map. */
  pointer-events: none;
}

.top > *,
.bottom > *:not(.tools),
.tools > * {
  pointer-events: auto;
}

.top {
  top: var(--top);
}

.bottom {
  bottom: var(--bottom);
}

.bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 48px;
  padding: 0 12px;
  border: var(--line);
  background: var(--yellow);
  font-family: var(--pixel);
  font-size: 25px;
  line-height: 1;
  text-decoration: none;
}

.bar.coral {
  background: var(--coral);
}

.bar span {
  padding: 2px 10px 4px;
  background: var(--ink);
  color: var(--white);
}

.tools {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.tools button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 50px;
  height: 50px;
  padding: 0;
  border: var(--line);
  background: var(--white);
  cursor: pointer;
}

.tools .on {
  background: var(--sky);
}

.bottom .button {
  flex: none;
}

.blocked {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 14px;
}

.blocked p {
  margin-top: 7px;
  font-size: 15px;
  line-height: 1.4;
}

.pin {
  display: block;
  padding: 0;
  border: 0;
  background: none;
  transform-origin: 50% 100%;
  cursor: pointer;
}

.pin.chosen {
  scale: 1.3;
}

.sticker {
  display: block;
  width: 52px;
  height: 42px;
  border: 3px solid var(--white);
  outline: 2px solid var(--ink);
  overflow: hidden;
}

.me {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 76px;
  height: 76px;
  border: 2px solid var(--blue);
  border-radius: 50%;
  background: rgb(47 75 216 / 24%);
  pointer-events: none;
}

/* On a laptop the list stays open beside the map. */
@media (min-width: 900px) {
  aside {
    display: flex;
    flex: none;
    flex-direction: column;
    width: 400px;
    border-right: var(--line);
    background: var(--white);
    overflow-y: auto;
  }

  .app-name {
    padding: 28px 20px 14px;
    font-size: 38px;
  }

  .score {
    padding: 14px;
    text-decoration: none;
  }

  .duel {
    display: flex;
    margin-top: 10px;
    border: var(--line);
    font-family: var(--pixel);
    font-size: 28px;
  }

  .duel > span {
    display: flex;
    flex-basis: 80px;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
  }

  .seat-1 {
    background: var(--red);
  }

  .seat-2 {
    justify-content: flex-end;
    background: var(--blue);
    color: var(--white);
  }

  .top > * {
    display: none;
  }

  .top > .coral {
    display: flex;
    width: 260px;
  }

  .bottom {
    right: 24px;
    left: auto;
    width: 400px;
    bottom: 24px;
  }

  .town :deep(.credit),
  .town:has(.panel) :deep(.credit) {
    top: auto;
    bottom: 8px;
  }
}
</style>
