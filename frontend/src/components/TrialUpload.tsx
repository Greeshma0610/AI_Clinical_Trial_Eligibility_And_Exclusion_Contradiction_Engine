import { useState, useRef } from 'react'

interface Props {
  onUpload: (file: File, title?: string, protocolId?: string) => Promise<void>
}

export function TrialUpload({ onUpload }: Props) {
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [protocolId, setProtocolId] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0]
    if (f?.name.toLowerCase().endsWith('.pdf')) {
      setFile(f)
      if (!title) setTitle(f.name.replace('.pdf', ''))
    } else {
      setFile(null)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setSubmitting(true)
    await onUpload(file, title || undefined, protocolId || undefined)
    setSubmitting(false)
    setFile(null)
    setTitle('')
    setProtocolId('')
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <div>
        <label className="mb-1 block text-sm text-slate-400">Protocol PDF</label>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          onChange={handleFileChange}
          className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200 file:mr-4 file:rounded file:border-0 file:bg-slate-700 file:px-4 file:py-2 file:text-slate-200"
        />
      </div>
      <div>
        <label className="mb-1 block text-sm text-slate-400">Title (optional)</label>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
          placeholder="Trial title"
        />
      </div>
      <div>
        <label className="mb-1 block text-sm text-slate-400">Protocol ID (optional)</label>
        <input
          type="text"
          value={protocolId}
          onChange={(e) => setProtocolId(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
          placeholder="e.g. NCT12345678"
        />
      </div>
      <button
        type="submit"
        disabled={!file || submitting}
        className="rounded-lg bg-slate-700 px-4 py-2 text-sm font-medium text-slate-200 hover:bg-slate-600 disabled:opacity-50"
      >
        {submitting ? 'Uploading…' : 'Upload Protocol'}
      </button>
    </form>
  )
}
