<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { get } from '../api'
import EntryPanel from '../components/EntryPanel.vue'
import PixelHero from '../components/PixelHero.vue'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'

const router = useRouter()
const session = useSession()
const { busy, problem, run } = useMove()

const email = ref('')
const password = ref('')

onMounted(async () => {
  try {
    const state = await get<{ needs_first_account: boolean }>('/auth/state')
    if (state.needs_first_account) router.replace('/setup')
  } catch {
    // Signing in will say what's wrong.
  }
})

const submit = () =>
  run(() => session.enter('login', { email: email.value, password: password.value }))
</script>

<template>
  <EntryPanel title="Sign in" :problem="problem" tone="white" @submit="submit">
    <template #banner>
      <p class="name">I Have<br />a Quest</p>
      <div class="heroes">
        <PixelHero :seat="1" :size="104" /><PixelHero :seat="2" :size="104" />
      </div>
    </template>
    <label class="field">
      Email
      <input
        v-model="email"
        type="email"
        autocomplete="username"
        placeholder="you@example.com"
        required
      />
    </label>
    <label class="field">
      Password
      <input v-model="password" type="password" autocomplete="current-password" required />
    </label>
    <p class="hint">You stay signed in on this phone.</p>
    <template #buttons>
      <button class="button yellow" :disabled="busy">Sign in</button>
      <RouterLink class="button" to="/join">I have an invite code</RouterLink>
    </template>
  </EntryPanel>
</template>

<style scoped>
.name {
  width: 100%;
  padding: 18px 12px 22px;
  border: var(--line);
  background: var(--yellow);
  box-shadow: 0 7px 0 var(--ink);
  font-family: var(--pixel);
  font-size: 62px;
  line-height: 0.82;
  text-align: center;
}

.heroes {
  display: flex;
  gap: 26px;
}
</style>
