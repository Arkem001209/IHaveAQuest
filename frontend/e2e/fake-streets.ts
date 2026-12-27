import { geoJSONToTile } from '@maplibre/geojson-vt'
import { fromGeojsonVt } from '@maplibre/vt-pbf'
import type { BrowserContext } from '@playwright/test'

/** A few made-up streets, so an outage at the map service can't fail the tests. */

const CENTRE = [144.9631, -37.8136] as const
const at = (x: number, y: number) => [CENTRE[0] + x * 0.004, CENTRE[1] + y * 0.003]

const line = (points: number[][], properties: object) => ({
  type: 'Feature' as const,
  properties,
  geometry: { type: 'LineString' as const, coordinates: points },
})
const area = (points: number[][], properties: object) => ({
  type: 'Feature' as const,
  properties,
  geometry: { type: 'Polygon' as const, coordinates: [[...points, points[0]!]] },
})

const steps = Array.from({ length: 21 }, (_, index) => index - 10)
const kind = (n: number) => (n % 5 === 0 ? 'primary' : n % 2 === 0 ? 'tertiary' : 'minor')
const streets = steps.flatMap((n) => [
  line([at(n, -10), at(n + 1, 10)], { class: kind(n), name: `North ${n + 11} Street` }),
  line([at(-10, n), at(10, n + 1)], { class: kind(n), name: `East ${n + 11} Street` }),
])

const LAYERS = {
  landcover: [area([at(1, 1), at(4, 1), at(4, 4), at(1.5, 4)], { class: 'grass' })],
  water: [area([at(-10, -7), at(10, -5), at(10, -4.6), at(-10, -6.4)], { class: 'river' })],
  transportation: [...streets, line([at(-6, -10), at(-4, 10)], { class: 'rail' })],
  transportation_name: streets,
  poi: [
    {
      type: 'Feature' as const,
      properties: { class: 'park', name: 'Test Gardens' },
      geometry: { type: 'Point' as const, coordinates: at(2.6, 2.6) },
    },
  ],
}

function tile(z: number, x: number, y: number): Buffer {
  const layers = Object.fromEntries(
    Object.entries(LAYERS).map(([name, features]) => [
      name,
      geoJSONToTile({ type: 'FeatureCollection', features }, z, x, y, {
        maxZoom: 14,
        extent: 4096,
        buffer: 64,
        clip: true,
      }),
    ]),
  )
  return Buffer.from(fromGeojsonVt(layers as never, { version: 2, extent: 4096 }))
}

export async function useFakeStreets(context: BrowserContext) {
  await context.route('https://tiles.openfreemap.org/**', (route) => {
    const { pathname } = new URL(route.request().url())
    const headers = { 'access-control-allow-origin': '*' }
    if (pathname === '/planet') {
      return route.fulfill({
        headers,
        json: {
          tilejson: '3.0.0',
          tiles: ['https://tiles.openfreemap.org/test/{z}/{x}/{y}.pbf'],
          minzoom: 0,
          maxzoom: 14,
        },
      })
    }
    const [z, x, y] = pathname.match(/\d+/g)!.map(Number) as [number, number, number]
    return route.fulfill({
      headers,
      contentType: 'application/x-protobuf',
      body: tile(z, x, y),
    })
  })
}
