
<script setup>
import { reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { createUserWithEmailAndPassword, signOut } from 'firebase/auth'
import { doc, serverTimestamp, setDoc } from 'firebase/firestore'
import { auth, db } from '../../firebase'

const router = useRouter()

const showPassword = ref(false)
const error = ref('')
const loading = ref(false)

const form = reactive({
  name: '',
  email: '',
  password: '',
  confirmPassword: '',
  role: 'caregiver',
})

function generatePairingCode() {
  return Array.from({ length: 6 }, () => Math.floor(Math.random() * 10)).join('')
}

async function handleRegister() {
  error.value = ''

  if (
    !form.name.trim() ||
    !form.email.trim() ||
    !form.password ||
    !form.confirmPassword
  ) {
    error.value = 'Please complete all fields.'
    return
  }

  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

  if (!emailPattern.test(form.email.trim())) {
    error.value = 'Please enter a valid email address.'
    return
  }

  if (form.password.length < 6) {
    error.value = 'Password must contain at least 6 characters.'
    return
  }

  if (form.password !== form.confirmPassword) {
    error.value = 'Passwords do not match.'
    return
  }

  loading.value = true

  try {
    const { user } = await createUserWithEmailAndPassword(
      auth,
      form.email.trim(),
      form.password,
    )

    const userData = {
      name: form.name.trim(),
      email: form.email.trim(),
      role: form.role,
      linkedPatients: [],
      createdAt: serverTimestamp(),
    }

    if (form.role === 'elderly') {
      userData.pairingCode = generatePairingCode()
    }

    try {
      // The Auth UID is the document ID — never user-supplied.
      await setDoc(doc(db, 'users', user.uid), userData)
    } catch (firestoreErr) {
      // Auth succeeded but the profile write failed. Sign the account out
      // and keep it recoverable: the profile is (re)created from Auth data
      // on the next login instead of forcing a duplicate registration.
      console.error('Firestore profile creation failed:', firestoreErr)
      await signOut(auth)
      error.value =
        'Your account was created, but we could not save your profile. ' +
        'Please sign in — your profile will be completed automatically.'
      return
    }

    router.push(
      form.role === 'elderly' ? '/elderly/dashboard' : '/caregiver/dashboard',
    )
  } catch (err) {
    switch (err.code) {
      case 'auth/email-already-in-use':
        error.value = 'An account with this email already exists.'
        break
      case 'auth/invalid-email':
        error.value = 'Please enter a valid email address.'
        break
      case 'auth/weak-password':
        error.value = 'Password must contain at least 6 characters.'
        break
      case 'auth/network-request-failed':
        error.value = 'Network error. Please check your connection.'
        break
      case 'auth/operation-not-allowed':
        error.value = 'Email/password sign-up is not enabled in Firebase Authentication.'
        break
      case 'auth/configuration-not-found':
        error.value = 'Authentication service not set up for this project.'
        break
      default:
        console.error('Registration error:', err.code, err.message)
        error.value = 'Registration failed. Please try again.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page register-page">

    <!-- Branding -->
    <div class="brand">
      <div class="brand-icon">
        <svg
          width="28"
          height="28"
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

    <!-- Registration card -->
    <div class="auth-card">
      <h2>Create an account</h2>
      <p class="subtitle">Start your journey with UbatCare.</p>

      <form @submit.prevent="handleRegister" novalidate>

        <!-- Full name -->
        <div class="field">
          <label for="name">Full name</label>
          <input
            id="name"
            v-model="form.name"
            type="text"
            placeholder="Enter your full name"
            autocomplete="name"
          />
        </div>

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
              placeholder="Create a password"
              autocomplete="new-password"
            />

            <button
              type="button"
              class="password-toggle"
              :aria-label="showPassword ? 'Hide passwords' : 'Show passwords'"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? 'Hide' : 'Show' }}
            </button>
          </div>
        </div>

        <!-- Confirm password -->
        <div class="field">
          <label for="confirmPassword">Confirm password</label>
          <input
            id="confirmPassword"
            v-model="form.confirmPassword"
            :type="showPassword ? 'text' : 'password'"
            placeholder="Confirm your password"
            autocomplete="new-password"
          />
        </div>

        <!-- Role selection -->
        <div class="field">
          <span class="field-label">Register as</span>

          <div class="role-picker">
            <button
              type="button"
              :class="{ active: form.role === 'caregiver' }"
              :aria-pressed="form.role === 'caregiver'"
              :disabled="loading"
              @click="form.role = 'caregiver'"
            >
              Caregiver
            </button>

            <button
              type="button"
              :class="{ active: form.role === 'elderly' }"
              :aria-pressed="form.role === 'elderly'"
              :disabled="loading"
              @click="form.role = 'elderly'"
            >
              Elderly
            </button>
          </div>
        </div>

        <!-- Validation error -->
        <p v-if="error" class="error" role="alert">
          {{ error }}
        </p>

        <!-- Register button -->
        <button type="submit" class="primary-btn" :disabled="loading">
          {{ loading ? 'Creating account...' : 'Create Account' }}
        </button>

      </form>

      <p class="switch-link">
        Already have an account?
        <RouterLink to="/login">Sign In</RouterLink>
      </p>
    </div>

  </div>
</template>

<style scoped src="../../assets/auth.css"></style>
