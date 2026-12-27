export interface Member {
  id: number
  name: string
  /** 1 is drawn in red and 2 in blue. */
  seat: 1 | 2
}

export interface Me {
  user: Member
  partner: Member | null
  invite_code: string | null
  time_zone: string
}

export interface Point {
  latitude: number
  longitude: number
}

export interface Place extends Point {
  id: number
  name: string | null
  saved: boolean
}

export interface Details {
  title: string
  note: string | null
  due_date: string | null
  due_time: string | null
  place: Place | null
}

export type Action =
  | 'ask'
  | 'edit'
  | 'cancel'
  | 'accept'
  | 'decline'
  | 'hand_back'
  | 'done'
  | 'undo'
  | 'heart'
  | 'ask_again'
  | 'ask_change'
  | 'ask_cancel'
  | 'agree_change'
  | 'decline_change'
  | 'withdraw_change'

export interface Change extends Details {
  id: number
  asked_by_id: number
  kind: 'change' | 'cancel'
  reason: string | null
  fields: (keyof Details)[]
}

export interface Quest extends Details {
  id: number
  version: number
  asker_id: number
  together: boolean
  status: 'open' | 'active' | 'declined' | 'done' | 'cancelled'
  seen: boolean
  late: boolean
  points: number
  created_at: string
  done_at: string | null
  done_by_id: number | null
  heart_sender_ids: number[]
  change: Change | null
  /** What the person signed in can do now. The server decides. */
  actions: Action[]
  waiting: 'answer' | 'change' | 'heart' | null
}

export interface QuestEvent {
  actor_id: number
  action: Action
  reason: string | null
  created_at: string
}

export interface QuestWithHistory extends Quest {
  history: QuestEvent[]
}

export interface Score {
  user_id: number
  points: number
}

export interface Month {
  month: string
  scores: Score[]
  leader_id: number | null
}

export interface Leaderboard {
  this_month: Month
  last_day: string
  past_months: Month[]
  lifetime: Score[]
}

/** The server answered, and the answer was no. */
export class Refused extends Error {
  constructor(
    readonly status: number,
    message: string,
    /** The latest version, when the quest had changed. */
    readonly quest: QuestWithHistory | null = null,
  ) {
    super(message)
  }
}

/** The server didn't answer. */
export class Unreachable extends Error {
  constructor() {
    super("Can't reach the server. Check your signal and try again.")
  }
}

interface Problem {
  msg: string
}

async function refusal(response: Response): Promise<Refused> {
  const detail = (await response.json().catch(() => null))?.detail
  if (Array.isArray(detail)) {
    const messages = (detail as Problem[]).map((problem) =>
      problem.msg.replace('Value error, ', ''),
    )
    return new Refused(response.status, messages.join('. '))
  }
  if (detail && typeof detail === 'object') {
    return new Refused(response.status, detail.message, detail.quest)
  }
  return new Refused(response.status, detail ?? 'Something went wrong.')
}

export async function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new Unreachable()
  }
  // The host answers with these while the server is starting.
  if ([502, 503, 504].includes(response.status)) throw new Unreachable()
  if (!response.ok) throw await refusal(response)
  return response.status === 204 ? (undefined as T) : response.json()
}

export const get = <T>(path: string) => send<T>('GET', path)
export const post = <T>(path: string, body?: unknown) => send<T>('POST', path, body)
export const patch = <T>(path: string, body: unknown) => send<T>('PATCH', path, body)
