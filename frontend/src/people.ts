import type { Member, Quest } from './api'

/** Whose colour a quest wears: the person it's for, or both. */
export function doerSeat(quest: Pick<Quest, 'together' | 'asker_id'>, me: Member): 1 | 2 | 'both' {
  if (quest.together) return 'both'
  if (quest.asker_id !== me.id) return me.seat
  return me.seat === 1 ? 2 : 1
}
