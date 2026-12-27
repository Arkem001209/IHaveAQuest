<script setup lang="ts">
import { computed } from 'vue'

import { COLOURS, glyph, type Glyph } from '../art'
import PixelArt from './PixelArt.vue'

const {
  name,
  colour = COLOURS.ink,
  size = 30,
} = defineProps<{ name: Glyph; colour?: string; size?: number }>()

const drawn = computed(() => glyph(name, colour))
</script>

<template>
  <PixelArt
    :rects="drawn.rects"
    :box="`${drawn.width} ${drawn.height}`"
    :width="size"
    :height="(size * drawn.height) / drawn.width"
  />
</template>
