import { QrCode } from 'lucide-react'
import ImageScanner from '@/components/ui/ImageScanner'
import { analyzeQR } from '@/utils/api'

export default function QRPage() {
  return <ImageScanner icon={<QrCode />} kind="QR Code Scanner" description="Decode a QR image and inspect its destination before following it."
    examples={[{ label: 'Suspicious Login QR', asset: 'login-qr.png' }, { label: 'Wikipedia QR', asset: 'reference-qr.png' }]}
    scan={analyzeQR} signals={['Decoded website addresses', 'UPI payment payloads', 'Phishing and domain risk signals']}
    hint="Include the whole QR code and its white border. Avoid opening a decoded destination until you recognize it." />
}
