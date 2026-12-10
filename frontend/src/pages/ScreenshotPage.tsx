import { Image } from 'lucide-react'
import ImageScanner from '@/components/ui/ImageScanner'
import { analyzeScreenshot } from '@/utils/api'

export default function ScreenshotPage() {
  return <ImageScanner icon={<Image />} kind="Screenshot OCR" description="Extract the text from a screenshot and check it for scam indicators."
    examples={[{ label: 'Fake Bank Alert Screenshot', asset: 'bank-alert.png' }, { label: 'Routine Delivery Screenshot', asset: 'delivery.png' }]}
    scan={analyzeScreenshot} signals={['Readable text extracted with OCR', 'Payment and credential requests', 'Suspicious language and links']}
    hint="Crop out private details and keep the full message text in view." />
}
