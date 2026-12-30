import { useEffect, useState } from 'react'
import { Navigate, useSearchParams } from 'react-router-dom'
import api, { getApiErrorMessage, logout, startGoogle } from '@/utils/api'
import { useAuthStore } from '@/store/useStore'

export default function AccountPage() {
  const { user, ready } = useAuthStore()
  const [linked, setLinked] = useState<boolean>()
  const [busy, setBusy] = useState(false)
  const [params] = useSearchParams()
  const [error, setError] = useState(() => {
    switch (params.get('error')) {
      case 'cancelled': return 'Google linking was cancelled. Your account is unchanged.'
      case 'mismatch': return 'Choose the Google account with the same email as your FraDec account.'
      default: return params.has('error') ? 'Google linking failed. Please try again.' : ''
    }
  })
  useEffect(() => {
    if (user) api.get('/auth/account').then(r => setLinked(r.data.linked))
      .catch(() => setError('Unable to refresh account details.'))
  }, [user])
  if (!ready) return <p role="status">Checking session…</p>
  if (!user) return <Navigate replace to="/login" />
  async function run(action: () => Promise<void>) {
    setBusy(true)
    try { await action() }
    catch (e) { setError(getApiErrorMessage(e, 'Please try again.')); setBusy(false) }
  }
  return <section className="surface auth-form-side max-w-lg mx-auto break-words">
    <h1>My account</h1><h2 className="mt-4 font-bold">{user.full_name}</h2><p>{user.email}</p>
    {linked === true && <p className="my-4">Google account connected</p>}
    {linked === false && <form className="my-6" onSubmit={e => {
      e.preventDefault()
      const password = String(new FormData(e.currentTarget).get('password'))
      void run(() => startGoogle(false, password))
    }}><fieldset disabled={busy}>
      <label className="field">Confirm password to link Google<input className="input" name="password" type="password" required autoComplete="current-password"/></label>
      <button className="secondary-button">Link Google account</button>
    </fieldset></form>}
    <details className="my-5 text-sm leading-6">
      <summary className="cursor-pointer py-3 text-emerald-300">Install FraDec on your phone</summary>
      <p>On iPhone, open FraDec in Safari, tap Share, then Add to Home Screen.</p>
      <p className="mt-2">On Android, open Chrome’s menu and tap Install app or Add to Home screen.</p>
      <p className="mt-2">Use the secure HTTPS site. Scans require an internet connection.</p>
    </details>
    {error && <p role="alert" className="form-error">{error}</p>}
    <button className="primary-button mt-4" disabled={busy} onClick={() => void run(logout)}>{busy ? 'Please wait…' : 'Sign out'}</button>
  </section>
}
