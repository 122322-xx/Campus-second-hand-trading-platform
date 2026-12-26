import { computed, reactive } from 'vue'
import { authApi } from '@/api'
import { TOKEN_KEY, USER_KEY } from '@/utils/storage'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export const authState = reactive({
  token: localStorage.getItem(TOKEN_KEY) || '',
  user: readUser(),
  ready: false,
})

let bootstrapPromise = null

function persistUser(user) {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user))
  } else {
    localStorage.removeItem(USER_KEY)
  }
}

function setUser(user) {
  authState.user = user
  persistUser(user)
}

export function clearSession() {
  authState.token = ''
  authState.user = null
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function bootstrap() {
  if (authState.ready) return Promise.resolve(authState)
  if (bootstrapPromise) return bootstrapPromise

  bootstrapPromise = (async () => {
    if (authState.token) {
      try {
        const user = await authApi.me()
        setUser(user)
      } catch (error) {
        if (error.status === 401) {
          clearSession()
        }
      }
    }
    authState.ready = true
    return authState
  })()

  return bootstrapPromise.finally(() => {
    bootstrapPromise = null
  })
}

export async function login(credentials) {
  const result = await authApi.login(credentials)
  authState.token = result.access_token
  localStorage.setItem(TOKEN_KEY, result.access_token)
  setUser(result.user)
  authState.ready = true
  return result.user
}

export async function register(payload) {
  await authApi.register(payload)
  return login({ student_no: payload.student_no, password: payload.password })
}

export async function logout() {
  try {
    if (authState.token) await authApi.logout()
  } finally {
    clearSession()
  }
}

export async function updateProfile(payload) {
  const user = await authApi.updateProfile(payload)
  setUser(user)
  return user
}

export function hasRole(role) {
  return Boolean(authState.user?.roles?.includes(role))
}

export function hasAnyRole(roles = []) {
  return roles.some((role) => hasRole(role))
}

export function isAuthenticated() {
  return Boolean(authState.token)
}

// B's Student dependency excludes AUDITOR even when the shared demo auditor row also
// carries STUDENT. Mirror that effective capability here so the UI never offers writes
// the API will reject.
export const isStudent = computed(() => hasRole('STUDENT') && !hasRole('AUDITOR'))
export const isAdmin = computed(() => hasRole('ADMIN'))
export const isAuditor = computed(() => hasRole('AUDITOR'))
export const isAdminOrAuditor = computed(() => hasRole('ADMIN') || hasRole('AUDITOR'))

export const useAuth = () => ({
  state: authState,
  isAuthenticated,
  isStudent,
  isAdmin,
  isAuditor,
  isAdminOrAuditor,
  hasRole,
  hasAnyRole,
  login,
  register,
  logout,
  updateProfile,
  clearSession,
  bootstrap,
})
