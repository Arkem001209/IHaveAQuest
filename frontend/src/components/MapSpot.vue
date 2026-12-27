<script setup lang="ts">
/** Holds its content to a point on the town map. */
import { Marker, type PositionAnchor } from 'maplibre-gl'
import { inject, onBeforeUnmount, watch, watchEffect } from 'vue'

import type { Point } from '../api'
import { mapKey } from './TownMap.vue'

const {
  point,
  anchor = 'bottom',
  layer = 1,
} = defineProps<{ point: Point; anchor?: PositionAnchor; layer?: number }>()

const map = inject(mapKey)!
const element = document.createElement('div')
const marker = new Marker({ element, anchor }).setLngLat([point.longitude, point.latitude])
// Markers announce themselves as buttons by default, but the content does that here.
element.removeAttribute('role')
element.removeAttribute('aria-label')
element.removeAttribute('tabindex')

watch(map, (ready) => ready && marker.addTo(ready), { immediate: true })
watch(
  () => [point.longitude, point.latitude] as [number, number],
  (place) => marker.setLngLat(place),
)
watchEffect(() => (element.style.zIndex = String(layer)))
onBeforeUnmount(() => marker.remove())
</script>

<template>
  <Teleport :to="element">
    <slot />
  </Teleport>
</template>
