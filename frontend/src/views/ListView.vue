<script setup lang="ts">
import QuestSections from '../components/QuestSections.vue'
import SignalNotice from '../components/SignalNotice.vue'
import ViewTabs from '../components/ViewTabs.vue'
import { useQuests } from '../stores/quests'
import { useSession } from '../stores/session'

const store = useQuests()
const session = useSession()
</script>

<template>
  <main class="list">
    <header><ViewTabs /></header>
    <SignalNotice />
    <h1 class="visually-hidden">Quests</h1>
    <RouterLink v-if="session.me?.invite_code" class="invite" to="/invite">
      Invite your partner
    </RouterLink>
    <QuestSections class="grow" />
    <footer>
      <button v-if="store.offline" class="button" disabled>Back when you have signal</button>
      <RouterLink v-else class="button yellow" to="/new">Ask for a quest</RouterLink>
    </footer>
  </main>
</template>

<style scoped>
.list {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 480px;
  min-height: 100dvh;
  margin: 0 auto;
  background: var(--white);
}

header {
  padding: var(--top) 14px 12px;
  border-bottom: var(--line);
  background: var(--pink);
}

.invite {
  padding: 14px;
  border-bottom: var(--line);
  background: var(--coral);
  font-weight: 600;
}

footer {
  position: sticky;
  bottom: 0;
  display: flex;
  padding: 12px 14px var(--bottom);
  background: var(--white);
}
</style>
