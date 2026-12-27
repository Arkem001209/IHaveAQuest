<script setup lang="ts">
import { computed } from 'vue'

import { pictureFor } from '../art'
import PixelArt from './PixelArt.vue'

const { title } = defineProps<{ title: string }>()

const picture = computed(() => pictureFor(title))
</script>

<template>
  <PixelArt class="scene" :rects="picture.scene" box="48 36" fill />
</template>

<style scoped>
.scene {
  width: 100%;
  height: 100%;
}
</style>
