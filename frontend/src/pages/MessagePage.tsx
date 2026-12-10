import { useState } from 'react'
import { MessageSquare } from 'lucide-react'
import { analyzeMessage } from '@/utils/api'
import { InputError, ScannerPanel } from '@/components/ui/ScannerPanel'

const sources = ['SMS', 'WhatsApp', 'Telegram', 'Social'] as const
type Source = typeof sources[number]
const examples: { label: string; text: string; source: Source }[] = [
  { label: 'KYC Block SMS', source: 'SMS', text: 'URGENT: Your bank account is blocked. Update your KYC at http://bank-kyc-verify.invalid and enter the OTP within 30 minutes.' },
  { label: 'Lottery Prize WhatsApp', source: 'WhatsApp', text: 'Congratulations! You won ₹50,000. Pay a ₹499 processing fee by UPI to claim your prize today.' },
  { label: 'Everyday Text', source: 'SMS', text: 'Hi Priya, are you free for lunch tomorrow? Meet at the café at 1.' },
]

export default function MessagePage() {
  const [text, setText] = useState('')
  const [source, setSource] = useState<Source>('SMS')
  return <ScannerPanel icon={<MessageSquare />} title="Message Scanner" description="Check SMS, WhatsApp, Telegram and social messages for scam signals."
    submitLabel="Analyze message" signals={['Urgent or threatening language', 'Requests for money or verification codes', 'Suspicious links and impersonation']}
    hint="Remove passwords, PINs, and verification codes from messages before submitting them."
    examples={examples.map(example => ({ label: example.label, fill: () => { setText(example.text); setSource(example.source) } }))}
    scan={async () => { if (!text.trim()) throw new InputError('Paste a message to analyze.'); return analyzeMessage(text, source.toLowerCase()) }}>
    <div className="field"><span id="message-source" className="field-label">Message source</span><div role="group" aria-labelledby="message-source" className="segment-group">{sources.map(option => <button type="button" key={option} aria-pressed={source === option} onClick={() => setSource(option)}>{option}</button>)}</div></div>
    <label className="field">Message content<textarea className="input" value={text} onChange={event => setText(event.target.value)} rows={6} placeholder="Paste the suspicious message here…" required /></label>
  </ScannerPanel>
}
