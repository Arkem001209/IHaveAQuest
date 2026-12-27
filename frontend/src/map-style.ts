import type { LayerSpecification, StyleSpecification } from 'maplibre-gl'

import { COLOURS } from './art'

/** Free street maps with no key. Our pins never go there, only the area being looked at. */
export const TILES = 'https://tiles.openfreemap.org/planet'

// Named in style.css. The map reads the weight from the name.
const FONT = ['Rubik Semibold']

const road = (id: string, classes: string[], widths: [number, number][]): LayerSpecification => ({
  id,
  type: 'line',
  source: 'streets',
  'source-layer': 'transportation',
  filter: ['match', ['get', 'class'], classes, true, false],
  layout: { 'line-cap': 'round', 'line-join': 'round' },
  paint: {
    'line-color': COLOURS.white,
    'line-width': ['interpolate', ['exponential', 1.5], ['zoom'], ...widths.flat()] as never,
  },
})

const label = {
  'text-font': FONT,
  'text-field': ['coalesce', ['get', 'name:en'], ['get', 'name']],
} as const

const halo = {
  'text-color': COLOURS.ink,
  'text-halo-color': COLOURS.white,
  'text-halo-width': 2,
}

/** Real streets in the app's own colours. */
export const mapStyle: StyleSpecification = {
  version: 8,
  sources: { streets: { type: 'vector', url: TILES } },
  layers: [
    { id: 'land', type: 'background', paint: { 'background-color': COLOURS.pink } },
    {
      id: 'parks',
      type: 'fill',
      source: 'streets',
      'source-layer': 'landcover',
      filter: ['match', ['get', 'class'], ['grass', 'wood'], true, false],
      paint: { 'fill-color': COLOURS.teal },
    },
    {
      id: 'playing-fields',
      type: 'fill',
      source: 'streets',
      'source-layer': 'landuse',
      filter: ['match', ['get', 'class'], ['pitch', 'stadium', 'cemetery'], true, false],
      paint: { 'fill-color': COLOURS.teal },
    },
    {
      id: 'water',
      type: 'fill',
      source: 'streets',
      'source-layer': 'water',
      paint: { 'fill-color': COLOURS.blue },
    },
    {
      id: 'creeks',
      type: 'line',
      source: 'streets',
      'source-layer': 'waterway',
      paint: { 'line-color': COLOURS.blue, 'line-width': 2 },
    },
    road(
      'paths',
      ['path', 'track'],
      [
        [14, 0],
        [15, 1],
        [18, 4],
      ],
    ),
    road(
      'streets',
      ['minor', 'service'],
      [
        [11, 0.5],
        [14, 2.6],
        [18, 16],
      ],
    ),
    road(
      'main-streets',
      ['tertiary'],
      [
        [10, 0.8],
        [14, 5],
        [18, 24],
      ],
    ),
    road(
      'main-roads',
      ['secondary', 'primary', 'trunk', 'motorway'],
      [
        [6, 0.8],
        [11, 3],
        [14, 8.5],
        [18, 34],
      ],
    ),
    {
      id: 'rail',
      type: 'line',
      source: 'streets',
      'source-layer': 'transportation',
      filter: ['==', ['get', 'class'], 'rail'],
      minzoom: 11,
      paint: { 'line-color': COLOURS.ink, 'line-width': 2, 'line-dasharray': [3, 2] },
    },
    {
      id: 'street-names',
      type: 'symbol',
      source: 'streets',
      'source-layer': 'transportation_name',
      minzoom: 13,
      layout: {
        ...label,
        'symbol-placement': 'line',
        'symbol-spacing': 350,
        'text-size': 13,
      } as never,
      paint: halo,
    },
    {
      id: 'park-names',
      type: 'symbol',
      source: 'streets',
      'source-layer': 'poi',
      filter: ['==', ['get', 'class'], 'park'],
      minzoom: 13,
      layout: { ...label, 'text-size': 14, 'text-max-width': 7 } as never,
      paint: { 'text-color': COLOURS.white, 'text-halo-color': '#0F7F74', 'text-halo-width': 1.5 },
    },
    {
      id: 'suburbs',
      type: 'symbol',
      source: 'streets',
      'source-layer': 'place',
      maxzoom: 15,
      layout: { ...label, 'text-size': 16, 'text-max-width': 8 } as never,
      paint: halo,
    },
  ],
}
