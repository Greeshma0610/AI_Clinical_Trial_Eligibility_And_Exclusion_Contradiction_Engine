import { useState } from 'react'
import type { PatientProfile } from '../api'

interface Props {
  onSubmit: (data: Partial<PatientProfile>) => Promise<void>
}

export function PatientProfileForm({ onSubmit }: Props) {
  const [name, setName] = useState('')
  const [age, setAge] = useState('')
  const [sex, setSex] = useState('')
  const [diagnosis, setDiagnosis] = useState('')
  const [egfr, setEgfr] = useState('')
  const [creatinine, setCreatinine] = useState('')
  const [hba1c, setHba1c] = useState('')
  const [bmi, setBmi] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    const clinical_data: Record<string, number | string> = {}
    if (egfr) clinical_data.egfr = Number(egfr)
    if (creatinine) clinical_data.creatinine = Number(creatinine)
    if (hba1c) clinical_data.hba1c = Number(hba1c)
    if (bmi) clinical_data.bmi = Number(bmi)
    await onSubmit({
      name: name || undefined,
      age: age ? Number(age) : undefined,
      sex: sex || undefined,
      diagnosis: diagnosis || undefined,
      clinical_data,
    })
    setSubmitting(false)
    setName('')
    setAge('')
    setSex('')
    setDiagnosis('')
    setEgfr('')
    setCreatinine('')
    setHba1c('')
    setBmi('')
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-sm text-slate-400">Name</label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
            placeholder="Patient name"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm text-slate-400">Age</label>
          <input
            type="number"
            value={age}
            onChange={(e) => setAge(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
            placeholder="e.g. 69"
          />
        </div>
      </div>
      <div>
        <label className="mb-1 block text-sm text-slate-400">Sex</label>
        <input
          type="text"
          value={sex}
          onChange={(e) => setSex(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
          placeholder="Male / Female"
        />
      </div>
      <div>
        <label className="mb-1 block text-sm text-slate-400">Diagnosis</label>
        <input
          type="text"
          value={diagnosis}
          onChange={(e) => setDiagnosis(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
          placeholder="Primary diagnosis"
        />
      </div>
      <div className="border-t border-slate-700 pt-3">
        <p className="mb-2 text-sm text-slate-500">Clinical values (for exclusion checks)</p>
        <div className="grid gap-2 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs text-slate-500">eGFR</label>
            <input
              type="number"
              value={egfr}
              onChange={(e) => setEgfr(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-800 px-2 py-1.5 text-sm text-slate-200"
              placeholder="e.g. 28"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Creatinine (mg/dL)</label>
            <input
              type="number"
              step="0.1"
              value={creatinine}
              onChange={(e) => setCreatinine(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-800 px-2 py-1.5 text-sm text-slate-200"
              placeholder="e.g. 1.5"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">HbA1c (%)</label>
            <input
              type="number"
              step="0.1"
              value={hba1c}
              onChange={(e) => setHba1c(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-800 px-2 py-1.5 text-sm text-slate-200"
              placeholder="e.g. 8.0"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">BMI</label>
            <input
              type="number"
              step="0.1"
              value={bmi}
              onChange={(e) => setBmi(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-800 px-2 py-1.5 text-sm text-slate-200"
              placeholder="e.g. 32"
            />
          </div>
        </div>
      </div>
      <button
        type="submit"
        disabled={submitting}
        className="rounded-lg bg-slate-700 px-4 py-2 text-sm font-medium text-slate-200 hover:bg-slate-600 disabled:opacity-50"
      >
        {submitting ? 'Creating…' : 'Create Profile'}
      </button>
    </form>
  )
}
