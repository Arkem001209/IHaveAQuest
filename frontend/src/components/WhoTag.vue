<script setup lang="ts">
import { computed } from 'vue'

import type { Quest } from '../api'
import { useSession } from '../stores/session'

const { quest } = defineProps<{ quest: Quest }>()

const session = useSession()
const doer = computed(() => (quest.asker_id === session.user.id ? session.partner : session.user))
</script>

<template>
  <span class="tag">
    <template v-if="quest.together">
      <span v-for="member in session.members" :key="member.id" :class="`seat-${member.seat}`">
        {{ member.name }}
      </span>
    </template>
    <span v-else :class="`seat-${doer.seat}`">For {{ doer.name }}</span>
  </span>
</template>

<style scoped>
.tag {
  display: inline-flex;
  font-size: 13px;
  font-weight: 600;
  line-height: 24px;
}

.tag span {
  padding: 0 8px;
}

.seat-1 {
  background: var(--red);
}

.seat-2 {
  background: var(--blue);
  color: var(--white);
}
</style>
