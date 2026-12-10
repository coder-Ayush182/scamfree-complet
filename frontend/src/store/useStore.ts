import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { AnalysisResult } from '@/utils/api'

interface User {
  id: number
  email: string
  full_name?: string | null
}

interface AuthState {
  user: User | null
  token: string | null
  setAuth: (user: User, token: string) => void
  clearAuth: () => void
}

interface ScanState {
  history: AnalysisResult[]
  addResult: (r: AnalysisResult) => void
  clearHistory: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      setAuth: (user, token) => {
        localStorage.setItem('sf_token', token)
        set({ user, token })
      },
      clearAuth: () => {
        localStorage.removeItem('sf_token')
        set({ user: null, token: null })
      },
    }),
    {
      name: 'sf-auth',
      onRehydrateStorage: () => (state) => {
        if (state?.token && state.token !== localStorage.getItem('sf_token')) {
          state.clearAuth()
        }
      },
    }
  )
)

export const useScanStore = create<ScanState>()((set) => ({
  history: [],
  addResult: (r) =>
    set((s) => ({ history: [r, ...s.history].slice(0, 50) })),
  clearHistory: () => set({ history: [] }),
}))
