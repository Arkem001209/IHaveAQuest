import { expect, it } from 'vitest'

import { pictureFor, toRects } from './art'

it.each([
  ['Pick up the parcel', 'parcel'],
  ['Return the library books', 'books'],
  ['Book the Easter flights', 'plane'],
  ["Choose Friday's film", 'film'],
  ['Plan a picnic', 'picnic'],
  ['FIX the wobbly shelf', 'fix'],
  ['Make your carbonara', 'cook'],
  ['Get oat milk and bread', 'fetch'],
  // Contains "get", "show" and "park", but only inside longer words.
  ['Shower together, no sparks', 'quest'],
])('draws "%s" as %s', (title, icon) => {
  expect(pictureFor(title).icon).toBe(icon)
})

it('joins neighbouring pixels of one colour and skips the gaps', () => {
  expect(toRects(['KK.K'], { K: 'black' })).toEqual([
    [0, 0, 2, 1, 'black'],
    [3, 0, 1, 1, 'black'],
  ])
})
