<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <div class="dashboard">
    <header class="topbar">
      <h1>UbatCare — Caregiver Dashboard</h1>
      <button class="link-btn" @click="router.push('/login')">Sign out</button>
    </header>
    <main class="content">
      <p class="placeholder">
        Placeholder dashboard — features coming soon. Authentication is not wired
        up yet; you navigated here directly for development.
      </p>
    </main>
  </div>
</template>

<style scoped>
.dashboard {
  min-height: 100vh;
  background: #f5f7fa;
}

.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 28px;
  background: #1e3a5f;
  color: #fff;
}

.topbar h1 {
  margin: 0;
  font-size: 20px;
}

.link-btn {
  background: none;
  border: 1px solid rgba(255, 255, 255, 0.5);
  color: #fff;
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
}

.link-btn:hover {
  background: rgba(255, 255, 255, 0.15);
}

.content {
  padding: 32px 28px;
}

.placeholder {
  background: #fff;
  border: 1px dashed #cbd5e1;
  border-radius: 12px;
  padding: 32px;
  color: #6b7a90;
  font-size: 15px;
}
</style>
