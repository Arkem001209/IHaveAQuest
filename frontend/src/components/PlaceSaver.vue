<script setup lang="ts">
/** Names a pin so both people can use it again, and renames the places already saved. */
import { ref } from 'vue'

import type { Place, Point } from '../api'
import { useQuests } from '../stores/quests'
import { useMove } from '../use-move'

const { point } = defineProps<{ point: Point }>()
const emit = defineEmits<{ saved: [place: Place]; close: [] }>()

const store = useQuests()
const { busy, problem, run } = useMove()

const name = ref('')
const renaming = ref<Place | null>(null)

const count = (place: Place) => {
  const quests = store.current.filter((quest) => quest.place?.id === place.id).length
  return quests === 1 ? '1 quest' : `${quests} quests`
}

function startRenaming(place: Place) {
  renaming.value = place
  name.value = place.name!
}

async function submit() {
  await run(async () => {
    if (renaming.value) {
      await store.renamePlace(renaming.value, name.value)
      renaming.value = null
      name.value = ''
    } else {
      emit('saved', await store.savePlace(name.value, point))
    }
  })
}
</script>

<template>
  <form @submit.prevent="submit">
    <h1>{{ renaming ? `Rename ${renaming.name}` : 'Save this place' }}</h1>
    <label class="field">
      Name it
      <input v-model="name" maxlength="40" placeholder="Supermarket" required />
    </label>
    <section v-if="store.places.length">
      <h2>Already saved</h2>
      <ul>
        <li v-for="place in store.places" :key="place.id">
          <strong>{{ place.name }}</strong>
          <span>{{ count(place) }}</span>
          <button type="button" :aria-label="`Rename ${place.name}`" @click="startRenaming(place)">
            Rename
          </button>
        </li>
      </ul>
    </section>
    <p class="hint">You both see the same saved places.</p>
    <div class="grow" />
    <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
    <div class="row">
      <button type="button" class="button" @click="renaming ? (renaming = null) : emit('close')">
        Go back
      </button>
      <button class="button yellow wide" :disabled="busy || store.offline">
        {{ renaming ? 'Rename' : 'Save place' }}
      </button>
    </div>
  </form>
</template>

<style scoped>
form {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 14px;
}

ul {
  margin: 6px 0 0;
  padding: 0;
  list-style: none;
}

li {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 44px;
  border-bottom: 3px solid #f3d3db;
  font-size: 14px;
}

li strong {
  flex: 1;
  min-width: 0;
  font-size: 16px;
  font-weight: 600;
  overflow-wrap: anywhere;
}

li button {
  min-height: 40px;
  padding: 0;
  border: 0;
  background: none;
  text-decoration: underline;
  cursor: pointer;
}
</style>
