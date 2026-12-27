<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { REFRESH_EVERY, useQuests } from './stores/quests'
import { useSession } from './stores/session'

const session = useSession()
const store = useQuests()
const router = useRouter()
const route = useRoute()

const starting = ref(session.me === null)
const failed = ref(false)

const onScreen = () => document.visibilityState === 'visible'

function refresh() {
  if (session.me && onScreen()) void store.refresh()
}

async function start() {
  failed.value = false
  if (session.me) {
    store.restore()
    await store.refresh()
    // The map may not load without a signal, but the list always does.
    if (store.offline && route.path === '/') await router.replace('/list')
    return
  }
  try {
    await session.check()
    starting.value = false
  } catch {
    failed.value = true
  }
}

watch(
  () => session.me?.user.id,
  async (id, before) => {
    // Before the first screen opens, the route doesn't say yet where the app is.
    await router.isReady()
    if (!id) {
      store.clear()
      if (!route.meta.open) router.replace('/sign-in')
      return
    }
    if (!before) {
      void store.refresh()
      if (route.meta.open) router.replace('/')
    }
  },
)

let timer: ReturnType<typeof setInterval>
onMounted(() => {
  void start()
  timer = setInterval(refresh, REFRESH_EVERY)
  document.addEventListener('visibilitychange', refresh)
  window.addEventListener('online', refresh)
})
onBeforeUnmount(() => {
  clearInterval(timer)
  document.removeEventListener('visibilitychange', refresh)
  window.removeEventListener('online', refresh)
})
</script>

<template>
  <main v-if="starting" class="starting">
    <img src="/icon.svg" alt="" width="96" height="96" />
    <h1>I Have a Quest</h1>
    <template v-if="failed">
      <p role="status">Can't reach the server.</p>
      <div class="row"><button class="button yellow" @click="start">Try again</button></div>
    </template>
    <p v-else role="status">Opening. If nobody has played for a while, it can take a minute.</p>
  </main>
  <RouterView v-else />
</template>

<style scoped>
.starting {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  min-height: 100dvh;
  padding: 24px;
  text-align: center;
  line-height: 1.4;
}
</style>
