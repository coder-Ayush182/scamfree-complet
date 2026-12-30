import { create } from 'zustand'
import type { AnalysisResult, AuthUser } from '@/utils/api'

interface AuthState {
  user: AuthUser | null
  ready: boolean
  setAuth: (user: AuthUser | null) => void
  clearAuth: () => void
}

interface ScanState {
  history: AnalysisResult[]
  addResult: (r: AnalysisResult) => void
  clearHistory: () => void
}

try {
  localStorage.removeItem('sf_token')
  localStorage.removeItem('sf-auth')
} catch {
  // Browsers may disable web storage. Authentication uses an HttpOnly cookie.
}

export const useAuthStore = create<AuthState>()(set => ({
  user: null, ready: false,
  setAuth: user => {
    if (useAuthStore.getState().user?.id !== user?.id) useScanStore.getState().clearHistory()
    set({ user, ready: true })
  },
  clearAuth: () => {
    useScanStore.getState().clearHistory()
    set({ user: null, ready: true })
  }
}))

export const useScanStore = create<ScanState>()((set) => ({
  history: [],
  addResult: (r) =>
    set((s) => ({ history: [r, ...s.history].slice(0, 50) })),
  clearHistory: () => set({ history: [] }),
}))
