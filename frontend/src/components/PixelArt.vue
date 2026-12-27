<script setup lang="ts">
import type { Rect } from '../art-data'

defineProps<{ rects: readonly Rect[]; box: string; fill?: boolean }>()
</script>

<template>
  <svg
    aria-hidden="true"
    :viewBox="`0 0 ${box}`"
    :preserveAspectRatio="fill ? 'xMidYMid slice' : undefined"
    shape-rendering="crispEdges"
  >
    <rect
      v-for="([x, y, width, height, colour], index) in rects"
      :key="index"
      :x="x"
      :y="y"
      :width="width"
      :height="height"
      :fill="colour"
    />
  </svg>
</template>
