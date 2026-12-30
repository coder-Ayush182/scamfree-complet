import axios from 'axios'
import { useAuthStore } from '@/store/useStore'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export interface AuthUser {
  picture?: string | null
  id: number
  email: string
  full_name: string | null
  created_at: string
}

// Only an invalidation signal crosses tabs. Each tab rechecks its own cookie.
export const sessionChannel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('fradec-session') : null

api.defaults.headers.common['X-FraDec-Request'] = '1'
api.interceptors.request.use(config => {
  const account = useAuthStore.getState().user
  if (account) config.headers.set('X-FraDec-Account', String(account.id))
  return config
})
api.interceptors.response.use(res => res, error => {
  const user = useAuthStore.getState().user
  if (error.response?.status === 401 && user &&
      error.config?.headers?.get?.('X-FraDec-Account') === String(user.id) &&
      !['/auth/token', '/auth/google'].includes(error.config?.url)) {
    useAuthStore.getState().clearAuth()
  }
  return Promise.reject(error)
})

export default api

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError<{ detail?: unknown }>(error)) return fallback
  const detail = error.response?.data?.detail
  if (typeof detail === 'string' && detail) return detail
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((issue: unknown) => {
      if (typeof issue !== 'object' || issue === null || !('msg' in issue) || typeof issue.msg !== 'string') return []
      return [issue.msg.replace(/^Value error, /, '')]
    })
    if (messages.length) return messages.join('. ')
  }
  return fallback
}

// ─── Types ────────────────────────────────────────────────────────────────────

export type RiskLabel = 'safe' | 'low' | 'medium' | 'high' | 'critical'
export type InputType = 'message' | 'url' | 'email' | 'screenshot' | 'qr' | 'upi'

export interface AnalysisResult {
  scan_id: number
  input_type: InputType
  risk_score: number
  risk_label: RiskLabel
  risk_percent: string
  flags: string[]
  safe_flags: string[]
  explanation: string
  recommendation: string
  features?: Record<string, unknown> | null
  ocr_text?: string | null
  decoded_value?: string | null
}

export interface DashboardStats {
  total_scans: number
  scam_count: number
  safe_count: number
  scam_rate: number
  by_type: Record<string, number>
  most_common_scam_type: string | null
}

export interface MonthlyTrend {
  month: string
  scam_count: number
  safe_count: number
}

export interface RecentScan {
  id: number
  input_type: InputType
  preview: string
  risk_score: number
  risk_label: RiskLabel
  created_at: string
}

// ─── API functions ─────────────────────────────────────────────────────────

export const analyzeMessage = (text: string, source?: string) =>
  api.post<AnalysisResult>('/analyze/message', { text, source }).then(r => r.data)

export const analyzeURL = (url: string) =>
  api.post<AnalysisResult>('/analyze/url', { url }).then(r => r.data)

export const analyzeEmail = (sender: string, body: string, subject?: string) =>
  api.post<AnalysisResult>('/analyze/email', { sender, body, subject }).then(r => r.data)

export const analyzeScreenshot = (file: File) => {
  const fd = new FormData()
  fd.append('file', file)
  return api.post<AnalysisResult>('/analyze/screenshot', fd, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }).then(r => r.data)
}

export const analyzeQR = (file: File) => {
  const fd = new FormData()
  fd.append('file', file)
  return api.post<AnalysisResult>('/analyze/qr', fd, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }).then(r => r.data)
}

export const analyzeUPI = (payload: {
  upi_id?: string
  request_text?: string
  amount?: number
  request_type?: string
}) => api.post<AnalysisResult>('/analyze/upi', payload).then(r => r.data)

export const getDashboardStats = () =>
  api.get<DashboardStats>('/dashboard/stats').then(r => r.data)

export const getMonthlyTrend = () =>
  api.get<MonthlyTrend[]>('/dashboard/trend').then(r => r.data)

export const getRecentScans = () =>
  api.get<RecentScan[]>('/dashboard/recent').then(r => r.data)

export type AssistantProvider = 'ollama' | 'gemini'

export const getAssistantProvider = (signal: AbortSignal) =>
  api.get<{ provider: AssistantProvider }>('/assistant/config', { signal, timeout: 5000 })
    .then(({ data }) => {
      if (data?.provider !== 'ollama' && data?.provider !== 'gemini') throw new Error('Invalid assistant provider')
      return data.provider
    })

export const chatWithAssistant = (message: string) =>
  api.post<{ reply: string }>('/assistant/chat', { message }, { timeout: 120000 })
    .then(r => r.data.reply)

export async function logout() {
  await api.post('/auth/logout')
  useAuthStore.getState().clearAuth()
  sessionChannel?.postMessage('changed')
  window.location.replace('/login')
}

export async function startGoogle(remember: boolean, password?: string) {
  const { data } = await api.post<{ url: string }>('/auth/google', { remember, link: password !== undefined, password })
  window.location.assign(data.url)
}
