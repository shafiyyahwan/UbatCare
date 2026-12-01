
<script setup>
import { reactive, ref } from 'vue'
import { useRouter, RouterLink } from 'vue-router'

const router = useRouter()
const showPassword = ref(false)

const form = reactive({
  email: '',
  password: '',
  role: 'caregiver',
})

function handleLogin() {
  // Temporary login for frontend development
  router.push(`/${form.role}-dashboard`)
}
</script>

<template>
  <div class="auth-page">

    <!-- Branding -->
    <div class="brand">
      <div class="brand-icon">
        <svg
          width="32"
          height="32"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
          <path d="m8.5 8.5 7 7" />
        </svg>
      </div>

      <h1>Ubat<span>Care</span></h1>
      <p>Care made simple.</p>
    </div>

    <!-- Login card -->
    <div class="auth-card">
      <h2>Welcome back!</h2>
      <p class="subtitle">Sign in to continue to your account.</p>

      <form @submit.prevent="handleLogin" novalidate>

        <!-- Email -->
        <div class="field">
          <label for="email">Email address</label>
          <input
            id="email"
            v-model="form.email"
            type="email"
            placeholder="Enter your email"
            autocomplete="email"
          />
        </div>

        <!-- Password -->
        <div class="field">
          <label for="password">Password</label>

          <div class="password-wrapper">
            <input
              id="password"
              v-model="form.password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Enter your password"
              autocomplete="current-password"
            />

            <button
              type="button"
              class="password-toggle"
              :aria-label="showPassword ? 'Hide password' : 'Show password'"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? 'Hide' : 'Show' }}
            </button>
          </div>
        </div>

        <!-- Role selection -->
        <div class="field">
          <span class="field-label">Continue as</span>

          <div class="role-picker">
            <button
              type="button"
              :class="{ active: form.role === 'caregiver' }"
              :aria-pressed="form.role === 'caregiver'"
              @click="form.role = 'caregiver'"
            >
              Caregiver
            </button>

            <button
              type="button"
              :class="{ active: form.role === 'elderly' }"
              :aria-pressed="form.role === 'elderly'"
              @click="form.role = 'elderly'"
            >
              Elderly
            </button>
          </div>
        </div>

        <!-- Sign in button -->
        <button type="submit" class="primary-btn">
          Sign In
        </button>

      </form>

      <p class="switch-link">
        Don't have an account?
        <RouterLink to="/register">Sign Up</RouterLink>
      </p>
    </div>

    <p class="footer-text">
      Supporting healthier lives, together.
    </p>

  </div>
</template>

<style scoped src="../../assets/auth.css"></style>
