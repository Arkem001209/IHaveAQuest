<template>
  <nav class="tabs" aria-label="Views">
    <RouterLink to="/">Map</RouterLink>
    <RouterLink to="/list">List</RouterLink>
    <RouterLink to="/scores">Scores</RouterLink>
  </nav>
</template>

<style scoped>
.tabs {
  display: flex;
  border: var(--line);
}

.tabs a {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  background: var(--white);
  font-family: var(--pixel);
  font-size: 24px;
  text-decoration: none;
}

.tabs .router-link-exact-active {
  background: var(--ink);
  color: var(--white);
}
</style>
