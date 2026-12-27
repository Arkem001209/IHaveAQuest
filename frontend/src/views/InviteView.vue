<script setup lang="ts">
import { ref } from 'vue'

import PixelHero from '../components/PixelHero.vue'
import { useSession } from '../stores/session'

const session = useSession()
const copied = ref(false)

async function copy() {
  try {
    await navigator.clipboard.writeText(session.me!.invite_code!)
    copied.value = true
  } catch {
    // The code is on the screen to read out or select.
  }
}
</script>

<template>
  <main class="screen invite">
    <div class="heroes">
      <PixelHero :seat="1" :size="130" />
      <PixelHero v-if="session.me?.partner" :seat="2" :size="130" />
      <span v-else class="empty">?</span>
    </div>
    <template v-if="session.me?.invite_code">
      <h1>Your map needs a second player</h1>
      <div class="panel code">
        <p>Give them this code</p>
        <strong>{{ session.me.invite_code }}</strong>
      </div>
      <p class="hint">Only someone with this code can join, and it works once.</p>
    </template>
    <h1 v-else>{{ session.partner.name }} is on the map</h1>
    <div class="grow" />
    <button v-if="session.me?.invite_code" class="button yellow" @click="copy">
      {{ copied ? 'Copied' : 'Copy code' }}
    </button>
    <RouterLink class="button" to="/">Go to the map</RouterLink>
  </main>
</template>

<style scoped>
.invite {
  background: var(--coral);
  text-align: center;
}

.heroes {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 20px;
  padding-top: 40px;
}

.empty {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 130px;
  height: 140px;
  border: 4px dashed var(--ink);
  font-family: var(--pixel);
  font-size: 84px;
}

h1 {
  margin-top: 12px;
  font-size: 46px;
}

.code {
  padding: 20px 8px 24px;
  font-weight: 600;
}

.code strong {
  display: block;
  margin-top: 8px;
  font-family: var(--pixel);
  font-size: clamp(40px, 13vw, 54px);
  font-weight: 400;
  line-height: 1;
}

.button {
  flex: none;
}
</style>
