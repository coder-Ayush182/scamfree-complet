import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useDropzone } from 'react-dropzone'
import { Camera, ImagePlus, X } from 'lucide-react'
import type { AnalysisResult } from '@/utils/api'
import { InputError, ScannerPanel } from './ScannerPanel'

const formats = { 'image/png': ['.png'], 'image/jpeg': ['.jpg', '.jpeg'], 'image/webp': ['.webp'] }

export default function ImageScanner({ icon, kind, description, examples, scan, signals, hint }: {
  icon: ReactNode; kind: string; description: string; examples: { label: string; asset: string }[]
  scan: (file: File) => Promise<AnalysisResult>; signals: string[]; hint: string
}) {
  const [file, setFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState('')
  const [preview, setPreview] = useState('')
  useEffect(() => {
    if (!file) { setPreview(''); return }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const select = (value: File | null) => { setFile(value); setFileError('') }
  return <ScannerPanel icon={icon} title={kind} description={description} signals={signals} hint={hint}
    submitLabel={kind === 'QR Code Scanner' ? 'Analyze QR code' : 'Analyze screenshot'}
    scan={async () => { if (!file) throw new InputError('Choose an image before running a scan.'); return scan(file) }}
    examples={examples.map(example => ({
      label: example.label,
      fill: async () => {
        const response = await fetch(import.meta.env.BASE_URL + 'examples/' + example.asset)
        if (!response.ok) throw new Error('Example unavailable')
        const data = await response.blob()
        if (data.type !== 'image/png') throw new Error('Invalid sample image')
        select(new File([data], example.asset, { type: data.type }))
      },
    }))}>
    {(busy, clearVerdict) => <ImageInput file={file} preview={preview} error={fileError} disabled={busy}
      setFile={value => { select(value); clearVerdict() }} onError={setFileError} />}
  </ScannerPanel>
}

function ImageInput({ file, preview, error, disabled, setFile, onError }: {
  file: File | null; preview: string; error: string; disabled: boolean
  setFile: (file: File | null) => void; onError: (error: string) => void
}) {
  const camera = useRef<HTMLInputElement>(null)
  const { getRootProps, getInputProps, isDragActive, open } = useDropzone({
    accept: formats, maxSize: 10 * 1024 * 1024, multiple: false, noClick: true, noKeyboard: true, disabled,
    onDropAccepted: ([next]) => setFile(next),
    onDropRejected: ([rejection]) => onError(rejection?.errors.some(item => item.code === 'file-too-large') ? 'Choose an image up to 10 MB.' : 'Choose one PNG, JPG, or WebP image.'),
  })
  return <div>
    <input ref={camera} hidden type="file" capture="environment" accept="image/jpeg,image/png,image/webp"
      disabled={disabled} aria-label="Camera image" onChange={event => {
        const image = event.target.files?.[0]
        event.target.value = ''
        if (!image) return
        if (!(image.type in formats)) return onError('Choose a PNG, JPG or WebP photo.')
        if (image.size > 10 * 1024 * 1024) return onError('Choose an image up to 10 MB.')
        setFile(image)
      }} />
    <div {...getRootProps({ className: 'drop-zone' + (isDragActive ? ' drag-active' : '') })}>
      <input {...getInputProps({ 'aria-label': 'Choose scan image' })} />
      {file ? <>
        {preview && <img src={preview} alt="Selected scan image" className="upload-preview" />}
        <div className="file-row"><div><strong>{file.name}</strong><small>{Math.max(1, Math.round(file.size / 1024))} KB</small></div><button className="icon-button" type="button" onClick={() => setFile(null)} aria-label="Remove image"><X size={18} /></button></div>
        <button className="text-button" type="button" onClick={open}>Choose a different image</button>
      </> : <>
        <span className="drop-icon"><ImagePlus size={26} /></span><strong>{isDragActive ? 'Drop image to attach' : 'Drop an image here'}</strong>
        <p>PNG, JPG or WebP · Maximum 10 MB</p>
        <div className="drop-actions">
          <button className="secondary-button" type="button" onClick={open}>Choose file</button>
          <button className="primary-button camera-action" type="button" onClick={() => camera.current?.click()}><Camera size={17}/>Take photo</button>
        </div>
      </>}
    </div>
    {error && <p role="alert" className="form-error">{error}</p>}
  </div>
}
