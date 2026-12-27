import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { load, save } from '../saved'
import { makeQuest, ME } from '../test-data'
import { useQuests } from './quests'
import { useSession } from './session'

type Answer = () => Response | Promise<Response>

const json =
  (body: unknown, status = 200) =>
  () =>
    Response.json(body, { status })
const board = { this_month: { month: '2026-12', scores: [], leader_id: null } }

let answers: Record<string, Answer>

beforeEach(() => {
  localStorage.clear()
  save('me', ME)
  setActivePinia(createPinia())
  answers = {
    'GET /api/quests': json([makeQuest()]),
    'GET /api/places': json([]),
    'GET /api/leaderboard': json(board),
  }
  vi.stubGlobal('fetch', async (url: string, { method }: RequestInit) => {
    const answer = answers[`${method} ${url}`]
    if (!answer) throw new Error(`Unexpected request: ${method} ${url}`)
    return answer()
  })
})

const noSignal: Answer = () => Promise.reject(new TypeError('Failed to fetch'))

describe('without a signal', () => {
  it('keeps showing the quests from last time', async () => {
    await useQuests().refresh()
    setActivePinia(createPinia())
    answers['GET /api/quests'] = noSignal

    const store = useQuests()
    store.restore()
    await store.refresh()

    expect(store.quests).toHaveLength(1)
    expect(store.offline).toBe(true)
  })

  it('treats a server that is still starting the same way', async () => {
    answers['GET /api/quests'] = () => new Response('Bad gateway', { status: 502 })
    const store = useQuests()
    await store.refresh()
    expect(store.offline).toBe(true)
    expect(useSession().me).toEqual(ME)
  })
})

describe('a move', () => {
  it('sends the version on screen and shows the result', async () => {
    const accepted = makeQuest({ version: 2, status: 'active', waiting: null })
    answers['POST /api/quests/1/accept'] = json(accepted)
    const store = useQuests()
    await store.refresh()
    const request = vi.spyOn(globalThis, 'fetch')

    await store.act(store.quests[0]!, 'accept')

    expect(request.mock.calls[0]![1]!.body).toBe('{"version":1}')
    expect(store.quests).toEqual([accepted])
  })

  it('shows the latest version when the quest had changed', async () => {
    const latest = makeQuest({ version: 2, title: 'Fix the door' })
    answers['POST /api/quests/1/accept'] = json(
      { detail: { message: 'Alex changed this quest.', quest: latest } },
      409,
    )
    const store = useQuests()
    await store.refresh()

    await expect(store.act(store.quests[0]!, 'accept')).rejects.toThrow('Alex changed this quest.')

    expect(store.quests[0]!.title).toBe('Fix the door')
  })

  it("isn't undone by a list that was asked for before it", async () => {
    const accepted = makeQuest({ version: 2, status: 'active', waiting: null })
    answers['POST /api/quests/1/accept'] = json(accepted)
    const store = useQuests()
    await store.refresh()

    let answerOldList!: () => void
    answers['GET /api/quests'] = () =>
      new Promise((resolve) => (answerOldList = () => resolve(json([makeQuest()])())))
    const refreshing = store.refresh()
    await store.act(store.quests[0]!, 'accept')
    answers['GET /api/quests'] = json([accepted])
    answerOldList()
    await refreshing

    expect(store.quests).toEqual([accepted])
  })
})

it('forgets everything on this phone when the sign-in has ended', async () => {
  const store = useQuests()
  await store.refresh()
  answers['GET /api/quests'] = json({ detail: 'Sign in first.' }, 401)

  await store.refresh()

  expect(useSession().me).toBeNull()
  expect(load('loaded')).toBeNull()
})
