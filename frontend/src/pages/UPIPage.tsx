import { useState } from 'react'
import { ArrowDownLeft, ArrowUpRight, CreditCard } from 'lucide-react'
import { analyzeUPI } from '@/utils/api'
import { InputError, ScannerPanel } from '@/components/ui/ScannerPanel'

const examples = [
  { label: 'Fake ₹5,000 Refund Collect Request', upi: 'refund2024@ybl', amount: '5000', type: 'collect', text: 'Approve this collect request and enter your UPI PIN to receive your ₹5,000 refund.' },
  { label: 'Merchant Pay Example', upi: 'cafe-demo@okicici', amount: '240', type: 'pay', text: 'Payment at the café for order 181.' },
  { label: 'Prize Processing Fee', upi: 'rewardsdesk@ybl', amount: '499', type: 'collect', text: 'Approve ₹499 to release your lottery prize. This offer expires in 10 minutes.' },
] as const

export default function UPIPage() {
  const [upi, setUpi] = useState('')
  const [request, setRequest] = useState('')
  const [amount, setAmount] = useState('')
  const [type, setType] = useState<'' | 'collect' | 'pay'>('')
  return <ScannerPanel icon={<CreditCard />} title="UPI Fraud Check" description="Review UPI IDs, payment requests, and refund claims before you approve."
    submitLabel="Analyze UPI request" signals={['Suspicious refund or prize claims', 'Collect requests disguised as credits', 'UPI handle and amount indicators']}
    hint="If someone is sending you money, you do not need to enter a UPI PIN. Verify the payee and amount independently."
    examples={examples.map(example => ({ label: example.label, fill: () => { setUpi(example.upi); setRequest(example.text); setAmount(example.amount); setType(example.type) } }))}
    scan={async () => {
      if (!upi.trim() && !request.trim()) throw new InputError('Enter a UPI ID or the request text.')
      const number = amount === '' ? undefined : Number(amount)
      if (number !== undefined && (!Number.isFinite(number) || number < 0)) throw new InputError('Enter a valid non-negative amount.')
      return analyzeUPI({ upi_id: upi.trim() || undefined, request_text: request.trim() || undefined, amount: number, request_type: type || undefined })
    }}>
    <label className="field">Request type<select className="input" value={type} onChange={event => setType(event.target.value === 'collect' ? 'collect' : event.target.value === 'pay' ? 'pay' : '')}><option value="">Detect from the link or message</option><option value="collect">Collect request</option><option value="pay">Pay a recipient</option></select></label>
    <div className="direction-grid">
      <div className="direction outgoing"><ArrowUpRight size={19} /><div><strong>Money leaving your account</strong><small>Approving a collect request or paying a recipient sends money.</small></div></div>
      <div className="direction incoming"><ArrowDownLeft size={19} /><div><strong>Receiving money</strong><small>A credit appears in your account without entering a PIN.</small></div></div>
    </div>
    <div className="fields-two"><label className="field">UPI ID<input className="input" value={upi} onChange={event => setUpi(event.target.value)} placeholder="name@provider" autoCapitalize="none" /></label>
    <label className="field">Amount (₹)<input className="input" type="number" min="0" step="any" value={amount} onChange={event => setAmount(event.target.value)} placeholder="0.00" /></label></div>
    <label className="field">Request text<textarea className="input" rows={4} value={request} onChange={event => setRequest(event.target.value)} placeholder="Paste the UPI message or payment note…" /></label>
  </ScannerPanel>
}
