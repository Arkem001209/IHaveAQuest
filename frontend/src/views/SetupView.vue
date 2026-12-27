<script setup lang="ts">
import { reactive } from 'vue'
import { useRouter } from 'vue-router'

import EntryPanel from '../components/EntryPanel.vue'
import NewAccountFields from '../components/NewAccountFields.vue'
import PixelHero from '../components/PixelHero.vue'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'

const router = useRouter()
const session = useSession()
const { busy, problem, run } = useMove()

const form = reactive({ setup_code: '', name: '', email: '', password: '' })

async function submit() {
  await run(async () => {
    await session.enter('signup', form)
    await router.replace('/invite')
  })
}
</script>

<template>
  <EntryPanel title="Start your map" :problem="problem" tone="yellow" @submit="submit">
    <template #banner>
      <div class="heroes">
        <PixelHero :seat="1" :size="104" /><PixelHero :seat="2" :size="104" />
      </div>
    </template>
    <label class="field">
      Setup code
      <input v-model="form.setup_code" type="password" autocomplete="off" required />
    </label>
    <NewAccountFields
      v-model:name="form.name"
      v-model:email="form.email"
      v-model:password="form.password"
    />
    <p class="hint">Next you get an invite code for your partner.</p>
    <template #buttons>
      <button class="button red" :disabled="busy">Create account</button>
    </template>
  </EntryPanel>
</template>

<style scoped>
.heroes {
  display: flex;
  gap: 26px;
}
</style>
