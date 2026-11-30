import { createRouter, createWebHistory } from 'vue-router'
import LoginView from '../views/LoginView.vue'
import DashboardView from '../views/DashboardView.vue'
import SimulatorView from '../views/SimulatorView.vue'
import { auth, refreshSession } from '../services/session.js'

const router = createRouter({ history: createWebHistory(), routes: [
  { path: '/', redirect: '/login' },
  { path: '/login', component: LoginView },
  { path: '/dashboard', component: DashboardView, meta: { requiresAuth: true } },
  { path: '/simulator', component: SimulatorView, meta: { requiresAuth: true } },
  { path: '/:pathMatch(.*)*', redirect: '/login' },
] })
router.beforeEach(async (to) => {
  try { await refreshSession() }
  catch { if (to.meta.requiresAuth) return '/login'; return true }
  if (to.meta.requiresAuth && !auth.authenticated) return '/login'
  if (to.path === '/login' && auth.authenticated) return '/dashboard'
  return true
})
export default router
