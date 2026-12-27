<script setup lang="ts">
import { computed } from 'vue'

import { heart } from '../art'
import BackButton from '../components/BackButton.vue'
import PixelArt from '../components/PixelArt.vue'
import PixelHero from '../components/PixelHero.vue'
import QuestScene from '../components/QuestScene.vue'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'
import { useQuest } from '../use-quest'
import { pointsText } from '../words'

const { id } = defineProps<{ id: number }>()

const store = useQuests()
const session = useSession()
const { quest } = useQuest(() => id)
const { busy, problem, run } = useMove()

const sent = computed(() => quest.value?.heart_sender_ids.includes(session.user.id) ?? false)
const byMe = computed(() => quest.value?.done_by_id === session.user.id)
</script>

<template>
  <main v-if="quest" class="thanks">
    <div class="picture">
      <QuestScene :title="quest.title" />
      <div class="back"><BackButton /></div>
      <PixelHero class="hero" :seat="session.partner.seat" :size="84" />
    </div>
    <div class="words">
      <h1>{{ quest.title }}</h1>
      <p v-if="quest.status === 'done'">
        {{ byMe ? 'You' : session.partner.name }} finished it
        {{ quest.points === 2 ? 'on time' : 'late' }}, for {{ pointsText(quest.points) }}
      </p>
      <p v-else>This quest isn't done any more.</p>
      <div class="grow" />
      <button
        class="heart"
        :aria-pressed="sent"
        :aria-label="`Send ${session.partner.name} a heart`"
        :disabled="busy || store.offline || !quest.actions.includes('heart')"
        @click="run(() => store.act(quest!, 'heart'))"
      >
        <PixelArt :rects="heart(sent)" box="11 10" width="176" height="160" />
      </button>
      <h2 role="status">
        {{ sent ? `Heart sent to ${session.partner.name}` : 'Tap to say thank you' }}
      </h2>
      <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
      <div class="grow" />
      <div class="row">
        <RouterLink
          v-if="quest.actions.includes('ask_again')"
          class="button"
          :to="`/new?again=${id}`"
          >Ask again</RouterLink
        >
        <RouterLink class="button yellow wide" to="/">Back to the map</RouterLink>
      </div>
    </div>
  </main>
</template>

<style scoped>
.thanks {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 480px;
  min-height: 100dvh;
  margin: 0 auto;
}

.picture {
  position: relative;
  flex: none;
  height: 36dvh;
  min-height: 200px;
  border-bottom: var(--line);
}

.back {
  position: absolute;
  top: var(--top);
  left: 14px;
}

.hero {
  position: absolute;
  right: 26px;
  bottom: 8px;
}

.words {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 20px 14px var(--bottom);
  text-align: center;
}

h1 {
  font-size: 40px;
  overflow-wrap: anywhere;
}

.heart {
  padding: 0;
  border: 0;
  background: none;
  cursor: pointer;
}

.heart:disabled {
  cursor: default;
}

.row {
  width: 100%;
}
</style>
