<script setup>
import { useRouter } from 'vue-router'
import { whenSignedOut } from './api.js'
import { prefs, t } from './i18n.js'
import { session, signOut } from './session.js'

const router = useRouter()
whenSignedOut(() => {
  if (!session.user) return
  session.user = null
  router.push('/login')
})

async function leave() {
  await signOut().catch(() => {})
  session.user = null
  router.push('/login')
}
</script>

<template>
  <header class="top">
    <div class="top-inner">
      <span class="brand">{{ t('app') }}</span>
      <nav v-if="session.user">
        <RouterLink to="/">{{ t('dashboard') }}</RouterLink>
        <RouterLink to="/reports" :class="{ 'router-link-exact-active': $route.path.startsWith('/reports') }">{{ t('reports') }}</RouterLink>
        <RouterLink v-if="session.user.role !== 'viewer'" to="/audit">{{ t('audit') }}</RouterLink>
      </nav>
      <div class="top-end">
        <button class="link" @click="prefs.lang = prefs.lang === 'en' ? 'zh' : 'en'">{{ t('otherLanguage') }}</button>
        <template v-if="session.user">
          <span class="who">{{ session.user.name }}</span>
          <button class="link" @click="leave">{{ t('signOut') }}</button>
        </template>
      </div>
    </div>
  </header>
  <main><RouterView /></main>
  <footer>{{ t('simulated') }}</footer>
</template>
