import { describe, expect, it } from 'vitest'

import { makeQuest, SAM } from './test-data'
import { badge, clockTime, dayName, dueText, today, whereAndWhen } from './words'

const TODAY = '2026-12-27'

it("takes today's date from the household's time zone, not the phone's", () => {
  const lateUtc = new Date('2026-12-27T14:00:00Z')
  expect(today('Australia/Melbourne', lateUtc)).toBe('2026-12-28')
  expect(today('Europe/London', lateUtc)).toBe('2026-12-27')
})

it.each([
  ['2026-12-27', 'today'],
  ['2026-12-28', 'tomorrow'],
  ['2026-12-26', 'yesterday'],
  ['2027-01-02', 'Saturday'],
  ['2027-01-03', '3 January'],
  ['2027-12-20', '20 December 2027'],
])('names %s', (date, name) => {
  expect(dayName(date, TODAY)).toBe(name)
})

it.each([
  ['00:00:00', '12 am'],
  ['12:00:00', '12 pm'],
  ['17:05:00', '5:05 pm'],
])('says %s as %s', (time, words) => {
  expect(clockTime(time)).toBe(words)
})

describe('when a quest is due', () => {
  it.each([
    [null, null, false, 'any time'],
    [TODAY, null, false, 'today'],
    [TODAY, '17:00:00', false, 'by 5 pm today'],
    ['2026-12-29', null, false, 'by Tuesday'],
    ['2026-12-25', null, true, 'was due Friday'],
  ])('%s %s', (due_date, due_time, late, words) => {
    expect(dueText({ due_date, due_time }, TODAY, late)).toBe(words)
  })

  it('comes after the place', () => {
    const place = { id: 1, name: 'Post office', saved: true, latitude: 0, longitude: 0 }
    expect(whereAndWhen(makeQuest({ place, due_date: TODAY }), TODAY)).toBe('Post office, today')
  })
})

it.each([
  [{ seen: false }, 'New'],
  [{ together: true }, 'Alex is in'],
  [{ status: 'done', waiting: 'heart' }, 'Send a heart'],
  [{ status: 'done', waiting: null, points: 1 }, '1 point'],
  [{ status: 'active', waiting: null, late: true }, 'Late'],
  [{ status: 'active', waiting: null }, 'On it'],
  [{ waiting: null, seen: false }, 'Not opened'],
] as const)('labels %o', (values, label) => {
  expect(badge(makeQuest(values), SAM.id, 'Alex')).toBe(label)
})
