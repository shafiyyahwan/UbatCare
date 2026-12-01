import { createRouter, createWebHistory } from 'vue-router'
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
  },
  {
    path: '/register',
    name: 'Register',
    component: Register,
  },
  // No route guards yet — dashboards are directly accessible during development.
  {
    path: '/caregiver-dashboard',
    name: 'CaregiverDashboard',
    component: CaregiverDashboard,
  },
  {
    path: '/elderly-dashboard',
    name: 'ElderlyDashboard',
    component: ElderlyDashboard,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
