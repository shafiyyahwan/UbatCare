import { createRouter, createWebHistory } from 'vue-router'
import { onAuthStateChanged } from 'firebase/auth'
import { doc, getDoc } from 'firebase/firestore'
import { auth, db } from '../firebase'
import Login from '../views/auth/Login.vue'
import Register from '../views/auth/Register.vue'
import CaregiverDashboard from '../views/caregiver/Dashboard.vue'
import ElderlyDashboard from '../views/elderly/Dashboard.vue'

const routes = [
  {
    path: '/',
    redirect: '/login',
  },
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: { guestOnly: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: Register,
    meta: { guestOnly: true },
  },
  {
    path: '/caregiver/dashboard',
    name: 'CaregiverDashboard',
    component: CaregiverDashboard,
    meta: { requiresRole: 'caregiver' },
  },
  {
    path: '/elderly/dashboard',
    name: 'ElderlyDashboard',
    component: ElderlyDashboard,
    meta: { requiresRole: 'elderly' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Resolves once Firebase Auth finishes restoring the session, so a hard
// page load on a guarded route doesn't bounce a signed-in user to /login.
function getCurrentUser() {
  return new Promise((resolve) => {
    const unsubscribe = onAuthStateChanged(auth, (user) => {
      unsubscribe()
      resolve(user)
    })
  })
}

async function getUserRole(uid) {
  const userDoc = await getDoc(doc(db, 'users', uid))
  return userDoc.exists() ? userDoc.data().role : null
}

router.beforeEach(async (to) => {
  const user = await getCurrentUser()

  if (to.meta.guestOnly && user) {
    const role = await getUserRole(user.uid)
    return role === 'elderly' ? '/elderly/dashboard' : '/caregiver/dashboard'
  }

  if (to.meta.requiresRole) {
    if (!user) {
      return { path: '/login', query: { redirect: to.fullPath } }
    }

    const role = await getUserRole(user.uid)
    if (role !== to.meta.requiresRole) {
      return role === 'elderly' ? '/elderly/dashboard' : '/caregiver/dashboard'
    }
  }

  return true
})

export default router
