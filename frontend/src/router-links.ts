import type { Quest } from './api'

/** The screen that deals with what a quest needs from you, or its details. */
export function questLink(quest: Quest): string {
  if (quest.waiting === 'change') return `/quests/${quest.id}/reply`
  if (quest.waiting === 'heart') return `/quests/${quest.id}/thanks`
  return `/quests/${quest.id}`
}
