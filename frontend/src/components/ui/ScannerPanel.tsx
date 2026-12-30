import { useEffect, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { AlertTriangle, ArrowRight, Check, ChevronRight, Fingerprint, Radar, ScanLine, ShieldCheck, Sparkles } from 'lucide-react'
import { getApiErrorMessage, type AnalysisResult } from '@/utils/api'
import { useAuthStore, useScanStore } from '@/store/useStore'
import { ResultCard, SectionHeader } from './ResultCard'
import { spring } from './motion'

type Example = { label: string; fill: () => void | Promise<void> }
const steps = ['Submitting input', 'Checking for fraud signals', 'Waiting for results']

export function ScannerPanel({ icon, title, description, examples, submitLabel, scan, children, signals, hint }: {
  icon: ReactNode; title: string; description: string; examples: Example[]; submitLabel: string
  scan: () => Promise<AnalysisResult>; children: ReactNode | ((busy: boolean, clearVerdict: () => void) => ReactNode); signals: string[]; hint: string
}) {
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [exampleLoading, setExampleLoading] = useState(false)
  const [error, setError] = useState('')
  const [stage, setStage] = useState(0)
  const inFlight = useRef(false)
  const addResult = useScanStore(state => state.addResult)

  useEffect(() => {
    if (!loading) return
    const timer = window.setInterval(() => setStage(previous => Math.min(previous + 1, steps.length - 1)), 650)
    return () => window.clearInterval(timer)
  }, [loading])

  function clearVerdict() {
    setResult(null)
    setError('')
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (inFlight.current) return
    inFlight.current = true
    setError('')
    setResult(null)
    setStage(0)
    setLoading(true)
    try {
      const owner = useAuthStore.getState().user?.id
      const response = await scan()
      if (owner !== useAuthStore.getState().user?.id) return
      setResult(response)
      addResult(response)
    } catch (failure) {
      setError(getApiErrorMessage(failure, failure instanceof Error && failure.name === 'InputError' ? failure.message : 'The scan could not complete. Check your connection and try again.'))
    } finally {
      inFlight.current = false
      setLoading(false)
    }
  }

  async function loadExample(example: Example) {
    if (inFlight.current) return
    inFlight.current = true
    setExampleLoading(true)
    setError('')
    setResult(null)
    try { await example.fill() }
    catch { setError('The example could not be loaded. Try again or choose your own file.') }
    finally { setExampleLoading(false); inFlight.current = false }
  }

  return <div className="scanner-page">
    <SectionHeader title={title} desc={description} icon={icon} section="DETECTION TOOLS" />
    <div className="scanner-grid">
      <div className="scanner-main">
        <form className="surface scanner-form" onSubmit={submit} onChangeCapture={clearVerdict}>
          <div className="card-heading"><span className="small-icon"><ScanLine size={18} /></span><div><h2>Scan input</h2><p>Enter the details you want to analyze.</p></div></div>
          <div className={'scan-input' + (loading ? ' is-scanning' : '')}>
            <fieldset disabled={loading || exampleLoading}>{typeof children === 'function' ? children(loading || exampleLoading, clearVerdict) : children}</fieldset>
            {loading && <span className="laser" aria-hidden="true" />}
          </div>
          <div className="examples"><span className="mono"><Sparkles size={13} /> TRY AN EXAMPLE</span><div>
            {examples.map(example => <button className="chip" key={example.label} type="button" disabled={loading || exampleLoading} onClick={() => void loadExample(example)}>{example.label}<ChevronRight size={13} /></button>)}
          </div></div>
          {error && <div className="form-error" role="alert"><AlertTriangle size={17} />{error}</div>}
          <motion.button className="primary-button scan-submit" type="submit" whileTap={{ scale: 0.98 }} transition={spring} disabled={loading || exampleLoading}><ScanLine size={17} />{loading ? 'Scanning…' : submitLabel}<ArrowRight size={16} /></motion.button>
        </form>
        <div className="sr-only" aria-live="polite">{loading ? 'Scan in progress.' : result ? 'Scan complete.' : ''}</div>
        <AnimatePresence mode="wait">
          {loading ? <motion.div className="surface scan-progress" key="progress" initial={{ opacity: 0, y: 7 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={spring}>
            <div className="mini-radar" aria-hidden="true"><Radar size={24} /></div><div><h2>Analysis in progress</h2><ol>{steps.map((label, index) => <li key={label} className={index === stage ? 'running' : index < stage ? 'done' : ''}>{index < stage ? <Check size={14} /> : <Fingerprint size={14} />}{label}</li>)}</ol></div>
          </motion.div> : result ? <motion.div key="result" initial={{ opacity: 0, y: 7 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={spring}><ResultCard result={result} /></motion.div> : null}
        </AnimatePresence>
      </div>
      <aside className="scanner-aside">
        <div className="surface side-info"><span className="small-icon"><Fingerprint size={17} /></span><h2>What we look for</h2><ul>{signals.map(signal => <li key={signal}><Check size={14} />{signal}</li>)}</ul></div>
        <div className="side-tip"><ShieldCheck size={19} /><div><h2>Scan safely</h2><p>{hint}</p></div></div>
      </aside>
    </div>
  </div>
}

export class InputError extends Error {
  name = 'InputError'
}
