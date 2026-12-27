<script setup lang="ts">
/** Asks for a quest, edits an open one, or asks to change or cancel an active one. */
import { computed, reactive, ref, useTemplateRef, watch } from 'vue'
import { useRouter } from 'vue-router'

import type { Place, Point, Quest } from '../api'
import BackButton from '../components/BackButton.vue'
import MapSpot from '../components/MapSpot.vue'
import PinShape from '../components/PinShape.vue'
import PixelHero from '../components/PixelHero.vue'
import PlaceSaver from '../components/PlaceSaver.vue'
import TownMap from '../components/TownMap.vue'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'
import { placeName } from '../words'

const { mode, id } = defineProps<{ mode: 'new' | 'edit' | 'change'; id?: number }>()

const router = useRouter()
const store = useQuests()
const session = useSession()
const { busy, problem, run } = useMove()
const town = useTemplateRef('town')

const source = computed(() => (id ? store.find(id) : undefined))
const form = reactive({
  title: '',
  note: '',
  due_date: '',
  due_time: '',
  together: false,
  reason: '',
})
const place = ref<Place | null>(null)
const pin = ref<Point | null>(null)
const cancelling = ref(false)
const naming = ref(false)
// One for each new quest, so that sending it twice still asks once.
const requestId = crypto.randomUUID()
const version = ref(0)

// Copies the quest once, so a refresh can't undo what's being typed.
const stop = watch(
  source,
  (quest) => {
    if (!quest) return
    const old = mode === 'new' && quest.due_date !== null && quest.due_date < store.today
    form.title = quest.title
    form.note = quest.note ?? ''
    form.due_date = old ? '' : (quest.due_date ?? '')
    form.due_time = old ? '' : (quest.due_time?.slice(0, 5) ?? '')
    form.together = quest.together
    place.value = quest.place
    version.value = quest.version
    queueMicrotask(() => stop())
  },
  { immediate: true },
)

const point = computed<Point | null>(() => place.value ?? pin.value)
const tip = computed(() => {
  if (place.value) return placeName({ place: place.value })
  return pin.value ? 'Pinned on the map' : 'Tap the map to drop a pin'
})
const canCancel = computed(() => source.value?.actions.includes('ask_cancel'))
const partner = computed(() => session.partner.name)
const preview = computed(
  () =>
    ({
      title: form.title,
      together: form.together,
      asker_id: source.value && mode !== 'new' ? source.value.asker_id : session.user.id,
    }) as Quest,
)
const heading = computed(
  () =>
    ({
      new: 'Ask for a quest',
      edit: 'Edit your quest',
      change: `Ask ${partner.value} for a change`,
    })[mode],
)
const sendLabel = computed(
  () => ({ new: 'Send quest', edit: 'Save changes', change: `Send to ${partner.value}` })[mode],
)

function drop(tapped: Point) {
  if (naming.value) return
  place.value = null
  pin.value = tapped
}

function pick(saved: Place) {
  pin.value = null
  place.value = saved
  // Below the place buttons, which would hide the pin.
  town.value?.goTo(saved, [0, 60])
}

function clear() {
  place.value = null
  pin.value = null
}

function saved(newPlace: Place) {
  naming.value = false
  pick(newPlace)
}

const details = () => ({
  title: form.title,
  note: form.note || null,
  due_date: form.due_date || null,
  due_time: (form.due_date && form.due_time) || null,
  place_id: place.value?.id ?? null,
  pin: place.value ? null : pin.value,
})

async function submit() {
  const sent = await run(() => {
    if (mode === 'new') {
      return store.ask({ request_id: requestId, together: form.together, ...details() })
    }
    // Send the version that was copied into the form, not one that arrived while typing.
    const quest = { ...source.value!, version: version.value }
    if (mode === 'edit') return store.edit(quest, { together: form.together, ...details() })
    return store.act(quest, 'changes', {
      kind: cancelling.value ? 'cancel' : 'change',
      details: cancelling.value ? null : details(),
      reason: form.reason,
    })
  })
  if (sent) router.replace(mode === 'new' ? '/' : `/quests/${sent.id}`)
}
</script>

<template>
  <main class="form-screen">
    <TownMap
      v-if="!cancelling"
      ref="town"
      class="town"
      :show="store.places"
      :centre="source?.place ?? undefined"
      @tap="drop"
    >
      <MapSpot v-if="point" :point="point">
        <PinShape :quests="[preview]" class="pin" />
      </MapSpot>
      <div class="top">
        <div class="row">
          <BackButton />
          <p class="tip">{{ tip }}</p>
        </div>
        <div v-if="!naming" class="chips">
          <button
            v-for="favourite in store.places"
            :key="favourite.id"
            type="button"
            class="button small plain"
            :aria-pressed="place?.id === favourite.id"
            @click="pick(favourite)"
          >
            {{ favourite.name }}
          </button>
          <button v-if="pin" type="button" class="button small plain" @click="naming = true">
            Save place
          </button>
        </div>
      </div>
      <button v-if="point && !naming" type="button" class="button small plain none" @click="clear">
        No place needed
      </button>
    </TownMap>

    <div v-if="naming && pin" class="sheet white">
      <PlaceSaver :point="pin" @saved="saved" @close="naming = false" />
    </div>
    <form v-else class="sheet" :class="mode" @submit.prevent="submit">
      <div class="row">
        <BackButton v-if="cancelling" />
        <h1>{{ heading }}</h1>
      </div>
      <div
        v-if="mode === 'change' && canCancel"
        class="choice"
        role="group"
        aria-label="What to ask"
      >
        <button type="button" :aria-pressed="!cancelling" @click="cancelling = false">
          Change it
        </button>
        <button type="button" :aria-pressed="cancelling" @click="cancelling = true">
          Cancel it
        </button>
      </div>
      <div v-if="mode !== 'change'" class="choice" role="group" aria-label="Who is it for">
        <button type="button" :aria-pressed="!form.together" @click="form.together = false">
          <PixelHero :seat="session.partner.seat" :size="28" />For {{ partner }}
        </button>
        <button type="button" :aria-pressed="form.together" @click="form.together = true">
          <PixelHero :seat="1" :size="28" /><PixelHero :seat="2" :size="28" />Both of us
        </button>
      </div>
      <template v-if="!cancelling">
        <label class="field">
          What do you need?
          <input v-model="form.title" maxlength="80" placeholder="Plan a picnic" required />
        </label>
        <label class="field">
          Note <small>(optional)</small>
          <input v-model="form.note" maxlength="500" />
        </label>
        <div class="row">
          <label class="field date">
            Due <small>(optional)</small>
            <input
              v-model="form.due_date"
              type="date"
              :min="mode === 'change' ? '' : store.today"
            />
          </label>
          <label class="field time">
            Time <small>(optional)</small>
            <input v-model="form.due_time" type="time" :disabled="!form.due_date" />
          </label>
        </div>
      </template>
      <label v-if="mode === 'change'" class="field">
        Reason <small>(optional)</small>
        <textarea v-model="form.reason" maxlength="500" />
      </label>
      <div class="grow" />
      <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
      <p v-if="mode === 'change'" class="hint">Nothing changes until {{ partner }} agrees.</p>
      <button
        class="button send"
        :class="mode === 'change' ? 'yellow' : 'blue'"
        :disabled="busy || store.offline"
      >
        {{ store.offline ? 'Back when you have signal' : sendLabel }}
      </button>
    </form>
  </main>
</template>

<style scoped>
.form-screen {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 480px;
  min-height: 100dvh;
  margin: 0 auto;
}

.town {
  flex: none;
  height: 42dvh;
  min-height: 300px;
}

.pin {
  pointer-events: none;
}

.top {
  position: absolute;
  z-index: 10;
  top: var(--top);
  right: 14px;
  left: 14px;
  pointer-events: none;
}

.top :deep(button) {
  pointer-events: auto;
}

.tip {
  display: flex;
  flex: 1;
  align-items: center;
  min-width: 0;
  min-height: 50px;
  padding: 0 12px;
  border: var(--line);
  background: var(--white);
  font-weight: 600;
}

.chips {
  display: flex;
  gap: 8px;
  margin: 10px -14px 0;
  padding: 0 14px;
  overflow-x: auto;
  scrollbar-width: none;
}

.chips [aria-pressed='true'] {
  background: var(--sky);
}

.none {
  position: absolute;
  z-index: 10;
  right: 14px;
  bottom: 34px;
}

.sheet {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 12px;
  padding: 16px 14px var(--bottom);
  border-top: var(--line);
  background: var(--yellow);
}

.sheet.white {
  background: var(--white);
}

.sheet.change {
  background: var(--sky);
}

.town + .sheet {
  padding-top: 16px;
}

.sheet:first-child {
  border-top: 0;
  padding-top: var(--top);
}

.choice {
  display: flex;
  border: var(--line);
}

.choice button {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 52px;
  padding: 0 8px;
  border: 0;
  background: var(--white);
  font-weight: 600;
  cursor: pointer;
}

.choice [aria-pressed='true'] {
  background: var(--ink);
  color: var(--white);
}

.date {
  flex: 1.3;
  min-width: 0;
}

.time {
  flex: 1;
  min-width: 0;
}

.send {
  flex: none;
}
</style>
