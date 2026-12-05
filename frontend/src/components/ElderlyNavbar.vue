
<script setup>
import { useRouter, useRoute } from "vue-router";

const router = useRouter();
const route = useRoute();

const navItems = [
  { id: "home", label: "Home", path: "/elderly/dashboard" },
  { id: "medicines", label: "Medicines", path: "/elderly/medicine" },
  { id: "history", label: "History", path: "/elderly/history" },
  { id: "profile", label: "Profile", path: "/elderly/profile" },
];

function isActive(item) {
  if (item.id === "medicines") {
    return [
      "/elderly/medicine",
      "/elderly/add-medicine",
      "/elderly/manual-medicine",
      "/elderly/scan-medicine",
    ].includes(route.path);
  }

  return route.path === item.path;
}
</script>

<template>
  <nav class="bottom-nav" aria-label="Main navigation">
    <button
      v-for="item in navItems"
      :key="item.id"
      type="button"
      class="nav-item"
      :class="{ active: isActive(item) }"
      :aria-current="isActive(item) ? 'page' : undefined"
      @click="router.push(item.path)"
    >
      <div class="nav-icon">
        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <!-- Home -->
          <template v-if="item.id === 'home'">
            <path d="m3 10 9-7 9 7" />
            <path d="M5 9v12h14V9" />
            <path d="M9 21v-7h6v7" />
          </template>

          <!-- Medicines -->
          <template v-else-if="item.id === 'medicines'">
            <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
            <path d="m8.5 8.5 7 7" />
          </template>

          <!-- History -->
          <template v-else-if="item.id === 'history'">
            <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
            <path d="M3 3v5h5" />
            <path d="M12 7v5l3 2" />
          </template>

          <!-- Profile -->
          <template v-else>
            <circle cx="12" cy="8" r="4" />
            <path d="M4 21v-2a8 8 0 0 1 16 0v2" />
          </template>
        </svg>
      </div>

      <span>{{ item.label }}</span>
    </button>
  </nav>
</template>

<style scoped>
.bottom-nav {
  flex-shrink: 0;
  display: flex;
  justify-content: space-around;
  gap: 2px;
  padding: 8px 6px;
  background: white;
  border-top: 1px solid var(--border);
  box-shadow: 0 -4px 18px rgba(112, 66, 173, 0.05);
}

.nav-item {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 4px 0;
  border: none;
  background: transparent;
  color: var(--muted);
  font-size: 10px;
  font-weight: 500;
  cursor: pointer;
}

.nav-icon {
  width: 48px;
  height: 35px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  transition: 0.2s ease;
}

.nav-item.active {
  color: var(--primary-dark);
  font-weight: 600;
}

.nav-item.active .nav-icon {
  background: var(--lavender);
}

button:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  .nav-icon {
    transition: none;
  }
}
</style>
