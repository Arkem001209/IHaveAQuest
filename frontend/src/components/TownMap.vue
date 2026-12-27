<script lang="ts">
import type { Map } from 'maplibre-gl'
import type { InjectionKey, ShallowRef } from 'vue'

export const mapKey: InjectionKey<ShallowRef<Map | null>> = Symbol('map')
</script>

<script setup lang="ts">
import { LngLat, LngLatBounds, Map as TownMap, setWorkerUrl, type LngLatLike } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import 'maplibre-gl/dist/maplibre-gl.css'
import { onBeforeUnmount, onMounted, provide, ref, shallowRef, useTemplateRef } from 'vue'

import type { Point } from '../api'
import { mapStyle } from '../map-style'
import { load, save } from '../saved'

setWorkerUrl(workerUrl)

interface View {
  center: [number, number]
  zoom: number
}

const MELBOURNE: View = { center: [144.9631, -37.8136], zoom: 12 }

const { show = [], centre } = defineProps<{
  /** Points to fit in view the first time, when no earlier view is remembered. */
  show?: Point[]
  /** Starts here instead of where the map was last left. */
  centre?: Point
}>()
const emit = defineEmits<{ tap: [point: Point] }>()

const box = useTemplateRef<HTMLElement>('box')
const map = shallowRef<Map | null>(null)
const streetsMissing = ref(false)
provide(mapKey, map)

const at = (point: Point): [number, number] => [point.longitude, point.latitude]

function startingView() {
  if (centre) return { center: at(centre), zoom: 15 }
  const last = load<View>('map-view')
  if (last) return last
  if (!show.length) return MELBOURNE
  const bounds = show.reduce((all, point) => all.extend(at(point)), new LngLatBounds())
  return { bounds, fitBoundsOptions: { padding: 80, maxZoom: 15 } }
}

onMounted(() => {
  const created = new TownMap({
    container: box.value!,
    style: mapStyle,
    ...startingView(),
    // The credit is part of this component, where the panels can't cover it.
    attributionControl: false,
    dragRotate: false,
    pitchWithRotate: false,
    touchPitch: false,
  })
  created.touchZoomRotate.disableRotation()
  created.keyboard.disableRotation()
  created.on('click', (event) => {
    const { lng, lat } = LngLat.convert(event.lngLat).wrap()
    emit('tap', { longitude: lng, latitude: lat })
  })
  created.on('moveend', () => {
    save('map-view', { center: created.getCenter().toArray(), zoom: created.getZoom() })
  })
  created.on('error', () => (streetsMissing.value = true))
  created.on('sourcedata', (event) => {
    if (event.isSourceLoaded) streetsMissing.value = false
  })
  map.value = created
})

onBeforeUnmount(() => {
  map.value?.remove()
  map.value = null
})

function goTo(point: Point, offset: [number, number] = [0, 0]) {
  const instant = matchMedia('(prefers-reduced-motion: reduce)').matches
  map.value?.easeTo({
    center: at(point) as LngLatLike,
    zoom: Math.max(map.value.getZoom(), 14),
    offset,
    duration: instant ? 0 : 400,
  })
}

defineExpose({ goTo })
</script>

<template>
  <div class="town">
    <div ref="box" class="canvas" />
    <slot />
    <p class="credit">
      <template v-if="streetsMissing">The streets aren't loading. Your pins still work. </template>
      <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener"
        >© OpenStreetMap</a
      >, <a href="https://openmaptiles.org/" target="_blank" rel="noopener">OpenMapTiles</a>,
      <a href="https://openfreemap.org" target="_blank" rel="noopener">OpenFreeMap</a>
    </p>
  </div>
</template>

<style scoped>
.town {
  position: relative;
  overflow: hidden;
  background: var(--pink);
}

.canvas {
  position: absolute;
  inset: 0;
  font: inherit;
}

.credit {
  position: absolute;
  left: 14px;
  bottom: 8px;
  max-width: calc(100% - 28px);
  padding: 2px 6px;
  background: var(--white);
  font-size: 12px;
}

.credit a {
  text-decoration: none;
}
</style>
