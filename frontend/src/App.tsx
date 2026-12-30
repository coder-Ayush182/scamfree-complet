import api, { sessionChannel, type AuthUser } from '@/utils/api'
import { useAuthStore } from '@/store/useStore'
import { Toaster } from 'react-hot-toast'
import AccountPage from '@/pages/AccountPage'
import { lazy, Suspense, useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Routes, Route } from 'react-router-dom'
import { MotionConfig } from 'framer-motion'
import Layout from '@/components/Layout'
import MessagePage from '@/pages/MessagePage'
import URLPage from '@/pages/URLPage'
import EmailPage from '@/pages/EmailPage'
import UPIPage from '@/pages/UPIPage'
import LoginPage from '@/pages/LoginPage'

const ScreenshotPage = lazy(() => import('@/pages/ScreenshotPage'))
const QRPage = lazy(() => import('@/pages/QRPage'))
const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const AssistantPage = lazy(() => import('@/pages/AssistantPage'))

function SessionGate({ entry }: { entry?: string }) {
  const { ready, user } = useAuthStore()
  if (!ready) return <main className="auth-page" role="status">Checking session…</main>
  if (entry) return user ? <Navigate to="/" replace /> : <LoginPage key={entry} />
  return user ? <Layout key={user.id} /> : <Navigate to="/login" replace />
}

export default function App() {
  const [unavailable, setUnavailable] = useState(false)
  useEffect(() => {
    let controller: AbortController | undefined
    async function refresh() {
      controller?.abort()
      controller = new AbortController()
      const { signal } = controller
      const previous = useAuthStore.getState()
      try {
        const { data } = await api.get<AuthUser | null>('/auth/session', { signal, timeout: 8000 })
        if (signal.aborted || previous !== useAuthStore.getState()) return
        if (data !== null && (!Number.isInteger(data.id) || typeof data.email !== 'string')) {
          throw new Error('Invalid session response')
        }
        if (!previous.ready || previous.user?.id !== data?.id || previous.user?.picture !== data?.picture) previous.setAuth(data)
        setUnavailable(false)
      } catch {
        if (!signal.aborted && !useAuthStore.getState().ready) setUnavailable(true)
      }
    }
    void refresh()
    const events = ['focus', 'online', 'fradec-session-refresh']
    events.forEach(event => window.addEventListener(event, refresh))
    sessionChannel?.addEventListener('message', refresh)
    return () => {
      controller?.abort()
      events.forEach(event => window.removeEventListener(event, refresh))
      sessionChannel?.removeEventListener('message', refresh)
    }
  }, [])
  if (unavailable) return <main className="auth-page">
    <p role="alert">Could not connect to FraDec to check your session.</p>
    <button className="primary-button" onClick={() => window.dispatchEvent(new Event('fradec-session-refresh'))}>Retry</button>
  </main>
  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <Toaster />
        <Routes>
          {['login', 'signup', 'forgot-password', 'reset-password', 'verify-email'].map(path =>
            <Route key={path} path={'/' + path} element={path === 'login' || path === 'signup' ? <SessionGate entry={path} /> : <LoginPage key={path} />} />)}
          <Route path="/" element={<SessionGate />}>
            <Route path="account" element={<AccountPage />} />
            <Route index element={
              <Suspense fallback={<p role="status">Loading dashboard…</p>}>
                <DashboardPage />
              </Suspense>
            } />
            <Route path="message" element={<MessagePage />} />
            <Route path="url" element={<URLPage />} />
            <Route path="email" element={<EmailPage />} />
            <Route path="screenshot" element={<Suspense fallback={<p role="status">Loading scanner…</p>}><ScreenshotPage /></Suspense>} />
            <Route path="qr" element={<Suspense fallback={<p role="status">Loading scanner…</p>}><QRPage /></Suspense>} />
            <Route path="upi" element={<UPIPage />} />
            <Route path="assistant" element={
              <Suspense fallback={<p role="status">Loading assistant…</p>}>
                <AssistantPage />
              </Suspense>
            } />
            <Route path="*" element={
              <section className="surface scanner-form">
                <h1 className="text-xl font-bold">Page not found</h1>
                <p className="muted mt-2">This FraDec page may have moved or the address may be incorrect.</p>
                <Link to="/" className="primary-button mt-4">Back to dashboard</Link>
              </section>
            } />
          </Route>
        </Routes>
      </BrowserRouter>
    </MotionConfig>
  )
}
