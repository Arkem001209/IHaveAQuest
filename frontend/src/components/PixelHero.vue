<script setup lang="ts">
import { computed } from 'vue'

import { hero } from '../art'
import PixelArt from './PixelArt.vue'

const { seat, size = 36 } = defineProps<{ seat: 1 | 2; size?: number }>()

const rects = computed(() => hero(seat))
</script>

<template>
  <PixelArt :rects="rects" box="14 15" :width="size" :height="(size * 15) / 14" />
</template>
