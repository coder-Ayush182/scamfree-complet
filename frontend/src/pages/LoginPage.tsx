import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowRight, Eye, EyeOff, Fingerprint, LockKeyhole, ShieldCheck } from 'lucide-react'
import api, { getApiErrorMessage, sessionChannel, startGoogle, type AuthUser } from '@/utils/api'
import { useAuthStore } from '@/store/useStore'
import { Brand, Helpline } from '@/components/Layout'
import { spring } from '@/components/ui/motion'

export default function LoginPage() {
  const { pathname, search, hash } = useLocation()
  const navigate = useNavigate()
  const { user, ready } = useAuthStore()
  const signup = pathname === '/signup'
  const login = pathname === '/login'
  const reset = pathname === '/reset-password'
  const verify = pathname === '/verify-email'
  const forgot = pathname === '/forgot-password'
  const token = new URLSearchParams(hash.slice(1)).get('token')
  const [visible, setVisible] = useState(false)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const [remember, setRemember] = useState(false)
  const reason = new URLSearchParams(search).get('error')
  const [error, setError] = useState(() => {
    switch (reason) {
      case 'link': return 'Sign in with your password, then open Account to link Google.'
      case 'cancelled': return 'Google sign-in was cancelled. You can try again or use your password.'
      case 'expired': return 'This sign-in attempt expired. Allow cookies and start again in this tab.'
      case 'configuration': return 'Google rejected the app credentials. Contact the site administrator.'
      default: return reason ? 'Google sign-in failed. Please try again.' : ''
    }
  })
  const waiting = signup && !!message
  const title = waiting ? 'Check your email' : signup ? 'Create an account' : login ? 'Welcome back' : verify ? 'Verify your email' :
    reset ? 'Choose a new password' : 'Forgot your password?'

  async function submit(form?: HTMLFormElement) {
    if (loading) return
    setError('')
    setLoading(true)
    try {
      if (!form) return await startGoogle(remember)
      const fields = Object.fromEntries(new FormData(form))
      if ((signup || reset) && fields.password !== fields.confirm_password) throw new Error('Passwords must match.')
      if (login || verify) {
        const { data } = verify
          ? await api.post<AuthUser>('/auth/verify', { token })
          : await api.post<AuthUser>('/auth/token', { ...fields, remember })
        useAuthStore.getState().setAuth(data)
        sessionChannel?.postMessage('changed')
        if (verify) navigate('/', { replace: true })
      } else {
        const endpoint = signup ? 'register' : forgot ? 'forgot' : 'reset'
        const { data } = await api.post('/auth/' + endpoint, { ...fields, token })
        setMessage(data.message)
        if (reset) {
          sessionChannel?.postMessage('changed')
          window.dispatchEvent(new Event('fradec-session-refresh'))
        }
      }
    } catch (failure) {
      setError(getApiErrorMessage(failure, failure instanceof Error && failure.message === 'Passwords must match.'
        ? failure.message : 'The request failed. Please try again.'))
    } finally {
      setLoading(false)
    }
  }

  return <main className="auth-page">
    <div className="cyber-grid" aria-hidden="true" />
    <div className="auth-top"><Brand /></div>
    <motion.div className="surface auth-shell" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={spring}>
      <section className="auth-visual">
        <div className="eyebrow mono"><Fingerprint size={15} /> FRADEC ACCOUNT</div>
        <motion.div className="auth-shield" aria-hidden="true" whileHover={{ scale: 1.08 }} transition={spring}><ShieldCheck size={72} strokeWidth={1.2} /></motion.div>
        <h2>Your scan history, in one place.</h2><p>Sign in to save new scans and follow your security activity over time.</p>
      </section>
      <section className="auth-form-side">
        <h1>{title}</h1>
        {message ? <p role="status" className="my-5">{message}</p> : <>
          <p>{forgot ? 'Enter your email to request a reset link.' : verify ? 'Verify your email to sign in and open your dashboard.' :
            reset ? 'Use at least 8 characters.' : 'Keep your FraDec scan history in sync.'}</p>
          {(login || signup) && <>
            <button className="google-button" disabled={loading} onClick={() => void submit()}>
              <svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19">
                <path fill="#4285F4" d="M22.6 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.94a5.07 5.07 0 0 1-2.2 3.32v2.76h3.56c2.08-1.92 3.3-4.74 3.3-8.09Z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.3-2.66l-3.56-2.76c-.98.66-2.23 1.05-3.74 1.05a6.61 6.61 0 0 1-6.17-4.56H2.15v2.84A11 11 0 0 0 12 23Z"/>
                <path fill="#FBBC05" d="M5.83 14.07a6.6 6.6 0 0 1 0-4.14V7.09H2.15a11 11 0 0 0 0 9.82Z"/>
                <path fill="#EA4335" d="M12 5.37c1.62 0 3.07.56 4.21 1.65l3.15-3.15A10.55 10.55 0 0 0 12 1a11 11 0 0 0-9.85 6.09l3.68 2.84A6.61 6.61 0 0 1 12 5.37Z"/>
              </svg>Continue with Google
            </button><div className="auth-divider">or use email</div>
          </>}
          <form aria-busy={loading} onSubmit={e => { e.preventDefault(); void submit(e.currentTarget) }}>
            <fieldset disabled={loading || (verify && !ready)}>
              {signup && <label className="field">Full name<input name="full_name" className="input" autoComplete="name" maxLength={100} required /></label>}
              {!reset && !verify && <label className="field">Email<input name="email" type="email" autoComplete="email" required className="input" placeholder="you@example.com" /></label>}
              {!forgot && !verify && <div className="field"><label htmlFor="password">Password</label>
                <div className="password-input"><input id="password" name="password" type={visible ? 'text' : 'password'} className="input" autoComplete={login ? 'current-password' : 'new-password'} minLength={login ? 1 : 8} required placeholder={login ? 'Your password' : 'At least 8 characters'} />
                <button type="button" className="icon-button" aria-label={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={17}/> : <Eye size={17}/>}</button></div></div>}
              {(signup || reset) && <label className="field">Confirm password<input name="confirm_password" type={visible ? 'text' : 'password'} autoComplete="new-password" className="input" required /></label>}
              {login && <div className="flex flex-wrap justify-between gap-2 text-sm"><label><input type="checkbox" checked={remember} onChange={e => setRemember(e.target.checked)} /> Remember me</label><Link className="text-cyan-300" to="/forgot-password">Forgot password?</Link></div>}
              {error && <p role="alert" className="form-error">{error}</p>}
              {verify && user ? <p role="status">You’re signed in as {user.email}. Sign out before verifying a different account.</p> :
              (verify || reset) && !token ? <p role="alert">Open the complete link from your email.</p> :
              <button className="primary-button auth-submit" type="submit"><LockKeyhole size={16}/>{loading ? 'Please wait…' : signup ? 'Create account' : login ? 'Sign in' : verify ? 'Verify email' : reset ? 'Reset password' : 'Send reset link'}<ArrowRight size={16}/></button>}
            </fieldset>
          </form>
        </>}
        <div className="mt-4 text-sm">
          {waiting ? <button type="button" className="text-emerald-300" onClick={() => setMessage('')}>Use a different email</button> :
            verify ? <Link className="text-emerald-300" to={user ? '/' : '/signup'}>{user ? 'Open dashboard' : 'Request a new signup link'}</Link> :
            <>{login ? 'New to FraDec? ' : ''}<Link className="text-emerald-300" to={login ? '/signup' : '/login'}>{login ? 'Sign up' : 'Back to sign in'}</Link></>}
        </div>
      </section>
    </motion.div>
    <Helpline />
  </main>
}
