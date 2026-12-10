import { useState } from 'react'
import { Link2 } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { analyzeURL } from '@/utils/api'
import { InputError, ScannerPanel } from '@/components/ui/ScannerPanel'

const examples = [
  ['Spoofed Bank Login .xyz', 'http://secure-bank-kyc-login.xyz/verify?ref=8822'],
  ['IP Address Login', 'http://192.0.2.25/verify/account'],
  ['Official Website', 'https://www.wikipedia.org/'],
] as const

export default function URLPage() {
  const [params] = useSearchParams()
  const initialUrl = params.get('url') ?? ''
  return <URLScanner key={initialUrl} initialUrl={initialUrl} />
}

function URLScanner({ initialUrl }: { initialUrl: string }) {
  const [url, setUrl] = useState(initialUrl)
  return <ScannerPanel icon={<Link2 />} title="URL Scanner" description="Inspect a website address for phishing and domain spoofing."
    submitLabel="Analyze URL" signals={['Domain and URL structure', 'Suspicious keywords and URL shorteners', 'IP addresses and lookalike patterns']}
    hint="Paste the address as text. Avoid opening a link you do not trust."
    examples={examples.map(([label, address]) => ({ label, fill: () => setUrl(address) }))}
    scan={async () => { if (!url.trim()) throw new InputError('Enter a URL to analyze.'); return analyzeURL(url.trim()) }}>
    <label className="field">Website address<div className="input-icon"><Link2 size={18} /><input className="input" inputMode="url" autoCapitalize="none" spellCheck={false} value={url} onChange={event => setUrl(event.target.value)} placeholder="https://example.org" required /></div></label>
  </ScannerPanel>
}
