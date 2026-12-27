<script setup lang="ts">
const name = defineModel<string>('name', { required: true })
const email = defineModel<string>('email', { required: true })
const password = defineModel<string>('password', { required: true })
</script>

<template>
  <label class="field">
    Your name
    <input v-model="name" autocomplete="given-name" maxlength="20" required />
  </label>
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
    Choose a password <small>(10 characters or more)</small>
    <input
      v-model="password"
      type="password"
      autocomplete="new-password"
      minlength="10"
      maxlength="200"
      required
    />
  </label>
</template>
