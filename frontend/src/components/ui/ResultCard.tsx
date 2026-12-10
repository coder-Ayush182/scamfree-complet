import type { ReactNode } from 'react'
import { AlertTriangle, BrainCircuit, CheckCircle2, Fingerprint, ShieldAlert, ShieldCheck, Waypoints } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'
import type { RiskLabel, AnalysisResult } from '@/utils/api'
import AnimatedNumber from './AnimatedNumber'
import { spring } from './motion'

const risks = {
  critical: { title: 'Critical', icon: ShieldAlert },
  high: { title: 'High risk', icon: ShieldAlert },
  medium: { title: 'Medium risk', icon: AlertTriangle },
  low: { title: 'Low risk', icon: ShieldCheck },
  safe: { title: 'Safe', icon: ShieldCheck },
}

export function RiskBadge({ label }: { label: RiskLabel }) {
  const { title, icon: Icon } = risks[label]
  return <span className={'risk-badge risk-' + label}><Icon size={13} />{title}</span>
}

export function ResultCard({ result }: { result: AnalysisResult }) {
  const reduced = useReducedMotion()
  const score = Math.min(100, Math.max(0, result.risk_score))
  const indicators = [...result.flags.map(text => ({ text, safe: false })), ...result.safe_flags.map(text => ({ text, safe: true }))]
  return <motion.article className={'surface scan-result risk-' + result.risk_label} aria-label="Scan verdict">
    <div className="result-top">
      <div className="gauge"><svg viewBox="0 0 108 108" aria-hidden="true"><circle cx="54" cy="54" r="46" className="gauge-track" /><motion.circle cx="54" cy="54" r="46" className="gauge-fill" initial={{ pathLength: reduced ? score / 100 : 0 }} animate={{ pathLength: score / 100 }} transition={{ duration: reduced ? 0 : 0.68 }} /></svg>
        <strong><AnimatedNumber value={score} suffix="%" /></strong></div>
      <div><span className="mono trim-label">SCAN #{result.scan_id}</span><h2>Analysis result</h2><RiskBadge label={result.risk_label} /><p className="muted text-sm mt-2">Threat score · {result.risk_percent}</p></div>
    </div>
    {indicators.length > 0 && <section className="result-block"><h3><Fingerprint size={16} /> Detected indicators</h3>
      <motion.ul initial="hidden" animate="shown" variants={{ shown: { transition: { staggerChildren: reduced ? 0 : 0.05 } } }}>
        {indicators.map(({ text, safe }, index) => <motion.li key={index} variants={{ hidden: { opacity: 0, y: 5 }, shown: { opacity: 1, y: 0, transition: spring } }}>
          {safe ? <CheckCircle2 size={16} className="text-emerald" /> : <AlertTriangle size={16} className="text-crimson" />} <span>{text}</span>
        </motion.li>)}
      </motion.ul></section>}
    {result.ocr_text && <section className="result-block"><h3>Extracted text</h3><pre>{result.ocr_text}</pre></section>}
    {result.decoded_value && <section className="result-block"><h3>Decoded QR content</h3><pre>{result.decoded_value}</pre></section>}
    <section className="result-block"><h3><BrainCircuit size={17} /> What this means</h3><p>{result.explanation}</p></section>
    <section className="result-block recommendation"><h3><Waypoints size={17} /> Recommended action</h3><p>{result.recommendation}</p></section>
    {!!Object.keys(result.features ?? {}).length && <details className="feature-details"><summary>Technical scan details</summary><pre>{JSON.stringify(result.features, null, 2)}</pre></details>}
  </motion.article>
}

export function SectionHeader({ icon, title, desc, section }: { icon: ReactNode; title: string; desc: string; section?: string }) {
  return <header className="page-heading">
    <div className="heading-icon">{icon}</div>
    <div>{section && <p className="eyebrow mono">{section}</p>}<h1>{title}</h1><p>{desc}</p></div>
  </header>
}
