import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import {
  get,
  patch,
  post,
  Refused,
  Unreachable,
  type Leaderboard,
  type Place,
  type Quest,
  type QuestWithHistory,
} from '../api'
import { load, save } from '../saved'
import { today } from '../words'
import { useSession } from './session'

interface Loaded {
  quests: Quest[]
  places: Place[]
  board: Leaderboard
  at: string
}

export const REFRESH_EVERY = 30_000
const SLOW_AFTER = 4_000

export const useQuests = defineStore('quests', () => {
  const session = useSession()

  const quests = ref<Quest[]>([])
  const places = ref<Place[]>([])
  const board = ref<Leaderboard | null>(null)
  const loadedAt = ref<Date | null>(null)
  const offline = ref(false)
  /** The free server sleeps when nobody uses it, and takes up to a minute to wake. */
  const slow = ref(false)
  const now = ref(new Date())

  let moves = 0
  let refreshing: Promise<void> | null = null

  function show(loaded: Loaded) {
    quests.value = loaded.quests
    places.value = loaded.places
    board.value = loaded.board
    loadedAt.value = new Date(loaded.at)
  }

  /** Shows what was last loaded, until the server answers. */
  function restore() {
    const loaded = load<Loaded>('loaded')
    if (loaded) show(loaded)
  }

  function clear() {
    quests.value = []
    places.value = []
    board.value = null
    loadedAt.value = null
  }

  async function fetchAll() {
    const before = moves
    const owner = session.me?.user.id
    const timer = setTimeout(() => (slow.value = true), SLOW_AFTER)
    try {
      const [newQuests, newPlaces, newBoard] = await Promise.all([
        get<Quest[]>('/quests'),
        get<Place[]>('/places'),
        get<Leaderboard>('/leaderboard'),
        // Finds out when the partner joins.
        session.me?.partner ? null : session.check(),
      ])
      offline.value = false
      if (session.me?.user.id !== owner) return
      // These answers may be older than a move made in the meantime.
      if (moves !== before) return await fetchAll()
      const loaded = {
        quests: newQuests,
        places: newPlaces,
        board: newBoard,
        at: new Date().toISOString(),
      }
      show(loaded)
      save('loaded', loaded)
    } catch (error) {
      if (error instanceof Refused && error.status === 401) session.forget()
      else offline.value = true
    } finally {
      clearTimeout(timer)
      slow.value = false
      now.value = new Date()
    }
  }

  function refresh(): Promise<void> {
    refreshing ??= fetchAll().finally(() => (refreshing = null))
    return refreshing
  }

  function replace(quest: Quest) {
    const index = quests.value.findIndex((other) => other.id === quest.id)
    if (index === -1) quests.value.push(quest)
    else quests.value[index] = quest
  }

  /** Makes a move, then shows its result, or the latest version if the server refused it. */
  async function move(request: () => Promise<QuestWithHistory>): Promise<QuestWithHistory> {
    try {
      const quest = await request()
      moves += 1
      replace(quest)
      void refresh()
      return quest
    } catch (error) {
      if (error instanceof Refused && error.quest) {
        moves += 1
        replace(error.quest)
      }
      if (error instanceof Refused && error.status === 401) session.forget()
      if (error instanceof Unreachable) offline.value = true
      throw error
    }
  }

  const act = (quest: Quest, path: string, body: object = {}) =>
    move(() => post(`/quests/${quest.id}/${path}`, { version: quest.version, ...body }))

  const answerChange = (quest: Quest, answer: 'agree' | 'decline' | 'withdraw') =>
    move(() => post(`/changes/${quest.change!.id}/${answer}`, { version: quest.version }))

  const ask = (body: object) => move(() => post('/quests', body))

  const edit = (quest: Quest, body: object) =>
    move(() => patch(`/quests/${quest.id}`, { version: quest.version, ...body }))

  async function open(id: number): Promise<QuestWithHistory> {
    const quest = await get<QuestWithHistory>(`/quests/${id}`)
    const isNew = !quest.seen && quest.asker_id !== session.user.id
    return isNew ? move(() => post(`/quests/${id}/seen`)) : quest
  }

  async function savePlace(name: string, point: { latitude: number; longitude: number }) {
    const place = await post<Place>('/places', { name, ...point })
    moves += 1
    places.value.push(place)
    return place
  }

  async function renamePlace(place: Place, name: string) {
    const renamed = await patch<Place>(`/places/${place.id}`, { name })
    moves += 1
    places.value = places.value.map((other) => (other.id === place.id ? renamed : other))
    void refresh()
  }

  const find = (id: number) => quests.value.find((quest) => quest.id === id)
  const waiting = computed(() => quests.value.filter((quest) => quest.waiting))
  const current = computed(() =>
    quests.value.filter((quest) => quest.status === 'open' || quest.status === 'active'),
  )
  const todayDate = computed(() => today(session.timeZone, now.value))

  return {
    quests,
    places,
    board,
    loadedAt,
    offline,
    slow,
    waiting,
    current,
    today: todayDate,
    restore,
    clear,
    refresh,
    act,
    answerChange,
    ask,
    edit,
    open,
    savePlace,
    renamePlace,
    find,
  }
})
