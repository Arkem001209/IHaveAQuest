import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { get, post, Refused, type Me, type Member } from '../api'
import { forgetEverything, load, save } from '../saved'

const NOBODY: Member = { id: 0, name: 'your partner', seat: 2 }

export const useSession = defineStore('session', () => {
  const me = ref<Me | null>(load<Me>('me'))

  function remember(value: Me) {
    me.value = value
    save('me', value)
  }

  function forget() {
    me.value = null
    forgetEverything()
  }

  /** Asks the server who is signed in. Throws if it can't be reached. */
  async function check() {
    try {
      remember(await get<Me>('/me'))
    } catch (error) {
      if (!(error instanceof Refused) || error.status !== 401) throw error
      forget()
    }
  }

  async function enter(path: 'login' | 'join' | 'signup', body: Record<string, string>) {
    const value = await post<Me>(`/auth/${path}`, body)
    // Another person's quests may still be on this phone.
    forgetEverything()
    remember(value)
  }

  async function signOut() {
    await post('/auth/logout')
    forget()
  }

  const user = computed(() => me.value?.user ?? NOBODY)
  const partner = computed(() => me.value?.partner ?? NOBODY)
  /** Both people in seat order, so red always comes before blue. */
  const members = computed(() =>
    me.value?.partner ? [user.value, partner.value].sort((a, b) => a.seat - b.seat) : [user.value],
  )
  const timeZone = computed(() => me.value?.time_zone ?? 'Australia/Melbourne')
  const nameOf = (id: number) => (id === user.value.id ? user.value.name : partner.value.name)

  return { me, user, partner, members, timeZone, nameOf, check, enter, signOut, forget }
})
