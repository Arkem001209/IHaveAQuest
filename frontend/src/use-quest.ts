import { computed, onMounted, ref, watch } from 'vue'

import { Refused, type Quest, type QuestWithHistory } from './api'
import { useQuests } from './stores/quests'

/** One quest, shown at once from the list and then kept up to date with it. */
export function useQuest(id: () => number) {
  const store = useQuests()
  const full = ref<QuestWithHistory | null>(null)
  const missing = ref(false)

  const quest = computed<Quest | null>(() => store.find(id()) ?? full.value)
  const history = computed(() => full.value?.history ?? [])

  async function fetchFull() {
    try {
      full.value = await store.open(id())
    } catch (error) {
      if (error instanceof Refused && error.status === 404) missing.value = true
      // Without a signal, the copy from the list still shows.
    }
  }

  onMounted(fetchFull)
  watch(
    () => store.find(id())?.version,
    (version) => {
      if (version !== undefined && full.value && version !== full.value.version) void fetchFull()
    },
  )

  return { quest, history, missing }
}
