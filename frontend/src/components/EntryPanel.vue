<script setup lang="ts">
/** The sign-in, join and first account screens: a banner, then a form. */
defineProps<{ title: string; problem: string; tone: 'white' | 'sky' | 'yellow' }>()
const emit = defineEmits<{ submit: [] }>()
</script>

<template>
  <main class="entry" :class="tone">
    <div class="banner"><slot name="banner" /></div>
    <form @submit.prevent="emit('submit')">
      <h1>{{ title }}</h1>
      <slot />
      <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
      <div class="grow" />
      <slot name="buttons" />
    </form>
  </main>
</template>

<style scoped>
.entry {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 480px;
  min-height: 100dvh;
  margin: 0 auto;
}

.banner {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 28px;
  padding: calc(40px + env(safe-area-inset-top)) 34px 0;
}

form {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 14px;
  padding: 20px 14px var(--bottom);
  border-top: var(--line);
}

.white form {
  background: var(--white);
}

.sky form {
  background: var(--sky);
}

.yellow form {
  background: var(--yellow);
}

/* Lets buttons sit in a row or fill one, as the design has them. */
form :deep(.button) {
  flex: none;
}
</style>
