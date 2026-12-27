<script setup lang="ts">
import { computed } from 'vue'

import type { Quest } from '../api'
import { COLOURS, pictureFor } from '../art'
import { doerSeat } from '../people'
import { useSession } from '../stores/session'
import PixelGlyph from './PixelGlyph.vue'

const { quest, size = 42 } = defineProps<{ quest: Quest; size?: number }>()

const session = useSession()
const seat = computed(() => doerSeat(quest, session.user))
const icon = computed(() => pictureFor(quest.title).icon)
</script>

<template>
  <span class="icon" :class="`for-${seat}`" :style="{ width: `${size}px`, height: `${size}px` }">
    <span v-if="seat === 'both'" class="inner">
      <PixelGlyph :name="icon" :size="Math.round(size * 0.48)" />
    </span>
    <PixelGlyph
      v-else
      :name="icon"
      :colour="seat === 1 ? COLOURS.ink : COLOURS.white"
      :size="Math.round(size * 0.62)"
    />
  </span>
</template>

<style scoped>
.icon {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  border: var(--line);
}

.for-1 {
  background: var(--red);
}

.for-2 {
  background: var(--blue);
}

.for-both {
  background: linear-gradient(135deg, var(--red) 50%, var(--blue) 50%);
}

.inner {
  padding: 3px;
  background: var(--white);
}
</style>
