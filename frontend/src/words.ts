/** Turns quests into the short phrases the screens show. */

import type { Action, Details, Quest, QuestEvent } from './api'

/** Today's date in the household's time zone, such as 2026-12-27. */
export function today(timeZone: string, now = new Date()): string {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(now)
  const part = (type: string) => parts.find((p) => p.type === type)!.value
  return `${part('year')}-${part('month')}-${part('day')}`
}

// Dates have no time zone, so do sums on them in UTC.
const asUtc = (date: string) => new Date(`${date}T00:00:00Z`)

const format = (date: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat('en-AU', { timeZone: 'UTC', ...options }).format(asUtc(date))

export const weekday = (date: string) => format(date, { weekday: 'long' })
export const dayOfMonth = (date: string) => format(date, { day: 'numeric' })
export const monthName = (month: string) => format(`${month}-01`, { month: 'long' })

export function dayName(date: string, today: string): string {
  const days = Math.round((asUtc(date).getTime() - asUtc(today).getTime()) / 86_400_000)
  if (days === 0) return 'today'
  if (days === 1) return 'tomorrow'
  if (days === -1) return 'yesterday'
  if (Math.abs(days) < 7) return weekday(date)
  // Close to New Year, "3 January" is clear without the year.
  const year = Math.abs(days) < 300 ? undefined : 'numeric'
  return format(date, { day: 'numeric', month: 'long', year })
}

export function clockTime(time: string): string {
  const [hours, minutes] = time.split(':').map(Number) as [number, number]
  const past = minutes ? `:${String(minutes).padStart(2, '0')}` : ''
  return `${hours % 12 || 12}${past} ${hours < 12 ? 'am' : 'pm'}`
}

export function dueText(
  { due_date, due_time }: Pick<Details, 'due_date' | 'due_time'>,
  today: string,
  late = false,
): string {
  if (!due_date) return 'any time'
  const day = dayName(due_date, today)
  const when = due_time ? `${clockTime(due_time)} ${day}` : day
  if (late) return `was due ${when}`
  return due_time || !['today', 'tomorrow'].includes(day) ? `by ${when}` : when
}

export const placeName = (details: Pick<Details, 'place'>) =>
  details.place ? (details.place.name ?? 'Pinned on the map') : 'No place'

/** Such as "Post office, by 5 pm Tuesday". */
export const whereAndWhen = (quest: Quest, today: string) =>
  `${placeName(quest)}, ${dueText(quest, today, quest.late)}`

export const pointsText = (points: number) => (points === 1 ? '1 point' : `${points} points`)

/** The label at the end of a row in the list. */
export function badge(quest: Quest, myId: number, partner: string): string {
  if (quest.waiting === 'answer') {
    if (quest.together) return `${partner} is in`
    return quest.seen ? 'To answer' : 'New'
  }
  if (quest.waiting === 'change') return 'Change asked'
  if (quest.waiting === 'heart') return 'Send a heart'
  switch (quest.status) {
    case 'done':
      return pointsText(quest.points)
    case 'declined':
      return 'Declined'
    case 'cancelled':
      return 'Cancelled'
  }
  if (quest.late) return 'Late'
  if (quest.change) return quest.change.asked_by_id === myId ? 'Change sent' : 'Change asked'
  if (quest.status === 'active') return 'On it'
  return quest.seen ? 'Opened' : 'Not opened'
}

const EVENTS: Record<Action, string> = {
  ask: 'asked for this',
  edit: 'edited it',
  cancel: 'cancelled it',
  accept: 'accepted it',
  decline: 'declined it',
  hand_back: 'handed it back',
  done: 'marked it done',
  undo: 'undid “done”',
  heart: 'sent a heart',
  ask_again: 'asked again',
  ask_change: 'asked for a change',
  ask_cancel: 'asked to cancel it',
  agree_change: 'agreed to that',
  decline_change: 'said no to that',
  withdraw_change: 'took that back',
}

export const eventText = (event: QuestEvent, who: string) => `${who} ${EVENTS[event.action]}`
