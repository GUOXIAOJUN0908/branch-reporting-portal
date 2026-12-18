import { reactive } from 'vue'
import { api } from './api.js'

export const session = reactive({ user: null, loaded: false })

export async function loadUser() {
  if (session.loaded) return
  try {
    session.user = await api('GET', '/me')
    session.loaded = true
  } catch (e) {
    session.user = null
    session.loaded = e.code === 'not_signed_in' // after a lost connection, ask again next time
  }
}

export async function signIn(username, password) {
  session.user = await api('POST', '/login', { username, password })
  session.loaded = true
}

export async function signOut() {
  await api('POST', '/logout')
  session.user = null
}
