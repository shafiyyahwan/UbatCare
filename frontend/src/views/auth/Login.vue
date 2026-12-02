
<script setup>
import { reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { signInWithEmailAndPassword } from 'firebase/auth'
import { doc, getDoc } from 'firebase/firestore'
import { auth, db } from '../../firebase'

const router = useRouter()

const showPassword = ref(false)
const error = ref('')
const loading = ref(false)

const form = reactive({
  email: '',
  password: '',
})

async function handleLogin() {
  error.value = ''

  if (!form.email.trim() || !form.password) {
    error.value = 'Please enter your email and password.'
    return
  }

  loading.value = true

  try {
    const { user } = await signInWithEmailAndPassword(
      auth,
      form.email.trim(),
      form.password,
    )

    const userDoc = await getDoc(doc(db, 'users', user.uid))
    const role = userDoc.exists() ? userDoc.data().role : null

    if (role === 'caregiver') {
      router.push('/caregiver/dashboard')
    } else if (role === 'elderly') {
      router.push('/elderly/dashboard')
    } else {
      error.value = 'Account profile not found. Please contact support.'
    }
  } catch (err) {
    switch (err.code) {
      case 'auth/invalid-credential':
      case 'auth/user-not-found':
      case 'auth/wrong-password':
        error.value = 'Incorrect email or password.'
        break
      case 'auth/too-many-requests':
        error.value = 'Too many attempts. Please try again later.'
        break
      case 'auth/network-request-failed':
        error.value = 'Network error. Please check your connection.'
        break
      default:
        error.value = 'Sign in failed. Please try again.'
    }
  } finally {
    loading.value = false
  }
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

        <!-- Validation error -->
        <p v-if="error" class="error" role="alert">
          {{ error }}
        </p>

        <!-- Sign in button -->
        <button type="submit" class="primary-btn" :disabled="loading">
          {{ loading ? 'Signing in...' : 'Sign In' }}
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
