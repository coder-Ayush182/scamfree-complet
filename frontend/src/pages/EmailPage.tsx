import { useState } from 'react'
import { Mail } from 'lucide-react'
import { analyzeEmail } from '@/utils/api'
import { InputError, ScannerPanel } from '@/components/ui/ScannerPanel'

const examples = [
  { label: 'Fake Account Suspension', sender: 'support@bank-kyc.invalid', subject: 'Urgent: Your account will be suspended', body: 'Verify your bank profile immediately at http://bank-kyc.invalid/verify. Enter your password and OTP within 30 minutes to avoid a permanent block.' },
  { label: 'Gift Card Impersonation', sender: 'manager@workplace-support.invalid', subject: 'Quick favor', body: 'I am in a meeting. Please buy gift cards, send me the codes, and keep this confidential.' },
  { label: 'Routine Meeting Update', sender: 'colleague@example.org', subject: 'Team meeting moved to Friday', body: 'Hi team, our weekly meeting will be Friday at 10 in the usual room. See you there.' },
]

export default function EmailPage() {
  const [sender, setSender] = useState('')
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  return <ScannerPanel icon={<Mail />} title="Email Analyzer" description="Inspect the sender, subject, and body of a suspicious email."
    submitLabel="Analyze email" signals={['Lookalike sender domains', 'Urgency and impersonation', 'Requests for credentials or payments']}
    hint="Copy the sender address directly from the message header. Leave personal identifiers and credentials out of the body."
    examples={examples.map(example => ({ label: example.label, fill: () => { setSender(example.sender); setSubject(example.subject); setBody(example.body) } }))}
    scan={async () => { if (!sender.trim() || !body.trim()) throw new InputError('Enter the sender address and email body.'); return analyzeEmail(sender.trim(), body, subject.trim() || undefined) }}>
    <div className="mail-fields"><label className="mail-row"><span>From</span><input className="input" type="text" inputMode="email" autoCapitalize="none" value={sender} onChange={event => setSender(event.target.value)} placeholder="Name <sender@example.org>" required /></label>
      <label className="mail-row"><span>Subject</span><input className="input" value={subject} onChange={event => setSubject(event.target.value)} placeholder="Subject line (optional)" /></label>
      <label className="field mail-body">Email body<textarea className="input" rows={6} value={body} onChange={event => setBody(event.target.value)} placeholder="Paste the full email body…" required /></label></div>
  </ScannerPanel>
}
