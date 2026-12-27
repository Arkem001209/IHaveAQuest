<script setup lang="ts">
import { reactive } from 'vue'

import EntryPanel from '../components/EntryPanel.vue'
import NewAccountFields from '../components/NewAccountFields.vue'
import PixelHero from '../components/PixelHero.vue'
import { useSession } from '../stores/session'
import { useMove } from '../use-move'

const session = useSession()
const { busy, problem, run } = useMove()

const form = reactive({ invite_code: '', name: '', email: '', password: '' })
</script>

<template>
  <EntryPanel
    title="Join the map"
    :problem="problem"
    tone="sky"
    @submit="run(() => session.enter('join', form))"
  >
    <template #banner>
      <div class="heroes">
        <PixelHero :seat="1" :size="104" />
        <span class="empty">?</span>
      </div>
    </template>
    <label class="field">
      Invite code
      <input
        v-model="form.invite_code"
        class="code"
        autocapitalize="characters"
        autocomplete="off"
        autocorrect="off"
        spellcheck="false"
        required
      />
    </label>
    <NewAccountFields
      v-model:name="form.name"
      v-model:email="form.email"
      v-model:password="form.password"
    />
    <template #buttons>
      <button class="button yellow" :disabled="busy">Join the map</button>
      <RouterLink class="link" to="/sign-in">I already have an account</RouterLink>
    </template>
  </EntryPanel>
</template>

<style scoped>
.heroes {
  display: flex;
  align-items: flex-end;
  gap: 18px;
}

.empty {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 104px;
  height: 112px;
  margin-bottom: 10px;
  border: 4px dashed var(--ink);
  background: rgb(255 253 251 / 70%);
  font-family: var(--pixel);
  font-size: 70px;
}

.field .code {
  min-height: 62px;
  font-family: var(--pixel);
  font-size: 34px;
  text-align: center;
  text-transform: uppercase;
}

.link {
  padding: 10px;
  font-size: 16px;
  font-weight: 500;
  text-align: center;
}
</style>
