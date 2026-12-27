<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import BackButton from '../components/BackButton.vue'
import PixelHero from '../components/PixelHero.vue'
import QuestSummary from '../components/QuestSummary.vue'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'
import { useQuest } from '../use-quest'

const { id, handBack } = defineProps<{ id: number; handBack: boolean }>()

const router = useRouter()
const store = useQuests()
const session = useSession()
const { quest } = useQuest(() => id)
const { busy, problem, run } = useMove()

const reason = ref('')
const allowed = computed(() => quest.value?.actions.includes(handBack ? 'hand_back' : 'decline'))

async function submit() {
  const path = handBack ? 'hand-back' : 'decline'
  const refused = await run(() => store.act(quest.value!, path, { reason: reason.value }))
  if (refused) router.replace('/list')
}
</script>

<template>
  <main v-if="quest" class="screen" :class="handBack ? 'hand-back' : 'decline'">
    <div class="row">
      <BackButton />
      <h1>{{ handBack ? 'Hand this one back?' : 'Decline this quest?' }}</h1>
    </div>
    <QuestSummary :quest="quest" />
    <label class="field">
      Tell {{ session.partner.name }} why <small>(optional)</small>
      <textarea v-model="reason" maxlength="500" />
    </label>
    <div class="grow" />
    <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
    <div class="row">
      <PixelHero :seat="session.partner.seat" :size="56" />
      <p class="hint">
        <template v-if="handBack">
          It goes back to {{ session.partner.name }}, who can change it and ask again. You lose no
          points.
        </template>
        <template v-else>
          {{ session.partner.name }} can change it and ask you again. Nobody loses points.
        </template>
      </p>
    </div>
    <div class="buttons">
      <button class="button" @click="router.back()">{{ handBack ? 'Keep it' : 'Go back' }}</button>
      <button
        class="button wide"
        :class="handBack ? 'yellow' : 'red'"
        :disabled="busy || store.offline || !allowed"
        @click="submit"
      >
        {{ handBack ? 'Hand it back' : 'Decline quest' }}
      </button>
    </div>
  </main>
</template>

<style scoped>
.decline {
  background: var(--pink);
}

.hand-back {
  background: var(--coral);
}

.buttons {
  display: flex;
  gap: 10px;
}
</style>
