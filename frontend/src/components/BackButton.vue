<script setup lang="ts">
import { useRouter } from 'vue-router'

import PixelGlyph from './PixelGlyph.vue'

const { to } = defineProps<{ to?: string }>()

const router = useRouter()

function back() {
  if (to) router.push(to)
  // Opened straight from an address, there's nothing to go back to.
  else if (window.history.state?.back) router.back()
  else router.push('/')
}
</script>

<template>
  <button type="button" class="back" aria-label="Back" @click="back">
    <PixelGlyph name="back" :size="22" />
  </button>
</template>

<style scoped>
.back {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 50px;
  height: 50px;
  padding: 0;
  border: var(--line);
  background: var(--white);
  cursor: pointer;
}
</style>
