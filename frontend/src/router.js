import { createRouter, createWebHistory } from 'vue-router'
import { loadUser, session } from './session.js'
import AuditPage from './pages/AuditPage.vue'
import DashboardPage from './pages/DashboardPage.vue'
import LoginPage from './pages/LoginPage.vue'
import ReportPage from './pages/ReportPage.vue'
import ReportsPage from './pages/ReportsPage.vue'
import UploadPage from './pages/UploadPage.vue'

export const routes = [
  { path: '/login', component: LoginPage },
  { path: '/', component: DashboardPage },
  { path: '/reports', component: ReportsPage },
  { path: '/reports/new', component: UploadPage, meta: { roles: ['maker'] } },
  { path: '/reports/:id(\\d+)', component: ReportPage, props: true },
  { path: '/audit', component: AuditPage, meta: { roles: ['maker', 'checker'] } },
  { path: '/:rest(.*)', redirect: '/' },
]

// These rules only decide which page to show. The server checks every request again.
export async function guard(to) {
  await loadUser()
  if (!session.user) return to.path === '/login' ? true : { path: '/login', query: { next: to.fullPath } }
  if (to.path === '/login') return '/'
  if (to.meta.roles && !to.meta.roles.includes(session.user.role)) return '/'
  return true
}

export const router = createRouter({ history: createWebHistory(), routes })
router.beforeEach(guard)
