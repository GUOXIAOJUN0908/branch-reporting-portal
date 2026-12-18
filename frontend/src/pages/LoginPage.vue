<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorText, t } from '../i18n.js'
import { signIn } from '../session.js'

const username = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)
const route = useRoute()
const router = useRouter()

async function go() {
  busy.value = true
  error.value = ''
  try {
    await signIn(username.value.trim(), password.value)
    const next = String(route.query.next ?? '/')
    router.push(/^\/(?![/\\])/.test(next) ? next : '/') // only pages of this site
  } catch (e) {
    error.value = e.code
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form class="card login" @submit.prevent="go">
    <h1>{{ t('signIn') }}</h1>
    <label>{{ t('username') }}<input v-model="username" autocomplete="username" autocapitalize="none" required /></label>
    <label>{{ t('password') }}<input v-model="password" type="password" autocomplete="current-password" required /></label>
    <p v-if="error" class="error" role="alert">{{ errorText(error) }}</p>
    <button class="primary" :disabled="busy">{{ t('signIn') }}</button>
  </form>
</template>
