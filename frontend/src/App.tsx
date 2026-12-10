import { lazy, Suspense } from 'react'
import { BrowserRouter, Link, Routes, Route } from 'react-router-dom'
import { MotionConfig } from 'framer-motion'
import Layout from '@/components/Layout'
import MessagePage from '@/pages/MessagePage'
import URLPage from '@/pages/URLPage'
import EmailPage from '@/pages/EmailPage'
import ScreenshotPage from '@/pages/ScreenshotPage'
import QRPage from '@/pages/QRPage'
import UPIPage from '@/pages/UPIPage'
import LoginPage from '@/pages/LoginPage'

const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const AssistantPage = lazy(() => import('@/pages/AssistantPage'))

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<Layout />}>
            <Route index element={
              <Suspense fallback={<p role="status">Loading dashboard…</p>}>
                <DashboardPage />
              </Suspense>
            } />
            <Route path="message" element={<MessagePage />} />
            <Route path="url" element={<URLPage />} />
            <Route path="email" element={<EmailPage />} />
            <Route path="screenshot" element={<ScreenshotPage />} />
            <Route path="qr" element={<QRPage />} />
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
