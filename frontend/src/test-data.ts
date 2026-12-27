import type { Me, Quest } from './api'

export const SAM = { id: 1, name: 'Sam', seat: 1 } as const
export const ALEX = { id: 2, name: 'Alex', seat: 2 } as const

/** Sam's phone. */
export const ME: Me = {
  user: SAM,
  partner: ALEX,
  invite_code: null,
  time_zone: 'Australia/Melbourne',
}

/** An open quest that Alex asked Sam for. */
export const makeQuest = (values: Partial<Quest> = {}): Quest => ({
  id: 1,
  version: 1,
  title: 'Fix the shelf',
  note: null,
  due_date: null,
  due_time: null,
  place: null,
  asker_id: ALEX.id,
  together: false,
  status: 'open',
  seen: true,
  late: false,
  points: 2,
  created_at: '2026-12-01T00:00:00Z',
  done_at: null,
  done_by_id: null,
  heart_sender_ids: [],
  change: null,
  actions: ['accept', 'decline'],
  waiting: 'answer',
  ...values,
})
