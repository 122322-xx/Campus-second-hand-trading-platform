import axios from 'axios'
import { TOKEN_KEY } from '@/utils/storage'

function normalizeOrigin(value) {
  const raw = String(value || 'http://127.0.0.1:8000').trim().replace(/\/+$/, '')
  return raw.endsWith('/api') ? raw.slice(0, -4) : raw
}

export const apiOrigin = normalizeOrigin(import.meta.env.VITE_API_BASE_URL)

const http = axios.create({
  baseURL: `${apiOrigin}/api`,
  timeout: 30000,
  headers: { Accept: 'application/json' },
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  // 默认使用当前登录会话；并发实验等场景会显式传入另一个账号的 token，此时不能覆盖。
  if (token && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const response = error.response
    const body = response?.data
    const url = String(error.config?.url || '')
    const status = response?.status

    if (
      status === 401 &&
      localStorage.getItem(TOKEN_KEY) &&
      !url.includes('auth/login') &&
      !url.includes('auth/register')
    ) {
      window.dispatchEvent(new Event('bookcycle:session-expired'))
    }

    if (!response) {
      const networkError = new Error(
        `无法连接书循环后端（${apiOrigin}），请确认 FastAPI 已启动并允许当前前端地址访问。`,
      )
      networkError.code = 'NETWORK_ERROR'
      networkError.status = 0
      networkError.original = error
      return Promise.reject(networkError)
    }

    const apiError = new Error(body?.message || `请求失败（${status}）`)
    apiError.code = body?.code || `HTTP_${status}`
    apiError.status = status
    apiError.fields = body?.fields || []
    apiError.line = body?.line
    apiError.original = error
    return Promise.reject(apiError)
  },
)

export function resolveAssetUrl(url) {
  if (!url) return ''
  if (/^(https?:)?\/\//i.test(url) || /^data:/i.test(url)) return url
  return `${apiOrigin}${url.startsWith('/') ? '' : '/'}${url}`
}

export function getErrorMessage(error, fallback = '操作失败，请稍后重试') {
  return error?.message || fallback
}

export default http
