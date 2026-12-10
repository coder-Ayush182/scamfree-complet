import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { ArrowLeft, ArrowRight, Eye, EyeOff, Fingerprint, LockKeyhole, ShieldCheck } from 'lucide-react'
import { getApiErrorMessage, login, register } from '@/utils/api'
import { useAuthStore, useScanStore } from '@/store/useStore'
import { Brand, Helpline } from '@/components/Layout'
import { spring } from '@/components/ui/motion'

export default function LoginPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [visible, setVisible] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const setAuth = useAuthStore(state => state.setAuth)
  const navigate = useNavigate()
  const creating = mode === 'register'

  async function authenticate() {
    if (loading) return
    setError('')
    if (creating && ([...password].length < 8 || new TextEncoder().encode(password).length > 72)) {
      setError('Choose a password with at least 8 characters and at most 72 bytes.')
      return
    }
    setLoading(true)
    try {
      const auth = creating ? await register(email.trim(), password, name.trim() || undefined) : await login(email.trim(), password)
      useScanStore.getState().clearHistory()
      setAuth(auth.user, auth.access_token)
      navigate('/', { replace: true })
    } catch (failure) {
      setError(getApiErrorMessage(failure, 'The request failed. Please try again.'))
    } finally {
      setLoading(false)
    }
  }

  return <main className="auth-page">
    <div className="cyber-grid" aria-hidden="true" />
    <div className="auth-top"><Brand /><Link to="/" className="secondary-button"><ArrowLeft size={15} /> Back to workspace</Link></div>
    <motion.div className="surface auth-shell" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={spring}>
      <section className="auth-visual">
        <div className="eyebrow mono"><Fingerprint size={15} /> FRADEC ACCOUNT</div>
        <motion.div className="auth-shield" aria-hidden="true" whileHover={{ scale: 1.08 }} transition={spring}><ShieldCheck size={72} strokeWidth={1.2} /></motion.div>
        <h2>Your scan history, in one place.</h2><p>Sign in to save new scans and follow your security activity over time.</p>
      </section>
      <section className="auth-form-side">
        <h1>{creating ? 'Create an account' : 'Welcome back'}</h1>
        <p>{creating ? 'Set up your FraDec workspace.' : 'Sign in to your FraDec workspace.'}</p>
        <div className="auth-switch" role="group" aria-label="Authentication mode">
          {(['login', 'register'] as const).map(option => <button key={option} type="button" disabled={loading} aria-pressed={option === mode}
            onClick={() => { setMode(option); setError(''); setVisible(false) }}>
            {option === mode && <motion.i layoutId="authTab" transition={spring} />}<span>{option === 'login' ? 'Sign in' : 'Register'}</span>
          </button>)}
        </div>
        <form onSubmit={event => { event.preventDefault(); void authenticate() }}>
          <fieldset disabled={loading}>
            <AnimatePresence initial={false}>
              {creating && <motion.label className="field" key="name" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                Full name<input className="input" placeholder="Your name (optional)" autoComplete="name" value={name} onChange={event => setName(event.target.value)} />
              </motion.label>}
            </AnimatePresence>
            <label className="field">Email<input className="input" type="email" autoComplete="email" required value={email} onChange={event => setEmail(event.target.value)} placeholder="you@example.com" /></label>
            <div className="field"><label htmlFor="auth-password">Password</label><div className="password-input"><input id="auth-password" className="input" type={visible ? 'text' : 'password'} autoComplete={creating ? 'new-password' : 'current-password'} required value={password} onChange={event => setPassword(event.target.value)} placeholder={creating ? 'At least 8 characters' : 'Your password'} />
            <button className="icon-button" type="button" aria-label={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></div>
            {error && <p className="form-error" role="alert">{error}</p>}
            <motion.button className="primary-button auth-submit" type="submit" whileTap={{ scale: 0.98 }} transition={spring}><LockKeyhole size={16} /> {loading ? 'Please wait…' : creating ? 'Create account' : 'Sign in'} <ArrowRight size={16} /></motion.button>
          </fieldset>
        </form>
        <Link className="guest-link" to="/message">Continue as a guest <ArrowRight size={14} /></Link>
      </section>
    </motion.div>
    <Helpline />
  </main>
}
