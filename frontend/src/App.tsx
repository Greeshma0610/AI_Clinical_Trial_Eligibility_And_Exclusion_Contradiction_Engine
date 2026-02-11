import { useState, useEffect } from 'react'
import {
  createPatientProfile,
  uploadTrialProtocol,
  createSampleTrial,
  analyzeEligibility,
  listPatientProfiles,
  listTrialProtocols,
  type PatientProfile,
  type TrialProtocol,
  type EligibilityAnalysis,
} from './api'
import { EligibilitySummary } from './components/EligibilitySummary'
import { PatientProfileForm } from './components/PatientProfileForm'
import { TrialUpload } from './components/TrialUpload'

function App() {
  const [patients, setPatients] = useState<PatientProfile[]>([])
  const [trials, setTrials] = useState<TrialProtocol[]>([])
  const [selectedPatient, setSelectedPatient] = useState<number | null>(null)
  const [selectedTrial, setSelectedTrial] = useState<number | null>(null)
  const [analysis, setAnalysis] = useState<EligibilityAnalysis | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [step, setStep] = useState<'upload' | 'analyze'>('upload')

  const refreshPatients = async () => {
    try {
      const data = await listPatientProfiles()
      setPatients(data)
    } catch {
      setPatients([])
    }
  }
  const refreshTrials = async () => {
    try {
      const data = await listTrialProtocols()
      setTrials(data)
    } catch {
      setTrials([])
    }
  }

  useEffect(() => {
    refreshPatients()
    refreshTrials()
  }, [])

  const handleCreatePatient = async (data: Partial<PatientProfile>) => {
    setError(null)
    try {
      const created = await createPatientProfile(data)
      await refreshPatients()
      setSelectedPatient(created.id)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to create patient')
    }
  }

  const handleUploadTrial = async (file: File, title?: string, protocolId?: string) => {
    setError(null)
    try {
      const created = await uploadTrialProtocol(file, title, protocolId)
      await refreshTrials()
      setSelectedTrial(created.id)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to upload trial')
    }
  }

  const handleLoadSampleTrial = async () => {
    setError(null)
    try {
      const created = await createSampleTrial()
      await refreshTrials()
      setSelectedTrial(created.id)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load sample trial')
    }
  }

  const handleAnalyze = async () => {
    if (!selectedPatient || !selectedTrial) return
    setError(null)
    setLoading(true)
    try {
      const result = await analyzeEligibility(selectedPatient, selectedTrial)
      setAnalysis(result)
      setStep('analyze')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Analysis failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-950">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur">
        <div className="mx-auto max-w-6xl px-4 py-4">
          <h1 className="font-sans text-xl font-bold text-white">
            Clinical Trial Eligibility Engine
          </h1>
          <p className="text-sm text-slate-400">
            AI-powered eligibility and silent exclusion analysis
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8">
        {error && (
          <div className="mb-6 rounded-lg border border-exclusion-500/50 bg-exclusion-500/10 px-4 py-3 text-exclusion-300">
            {error}
          </div>
        )}

        <div className="grid gap-8 lg:grid-cols-2">
          <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-6">
            <h2 className="mb-4 font-semibold text-slate-100">Patient Profile</h2>
            <PatientProfileForm onSubmit={handleCreatePatient} />
            <div className="mt-4">
              <label className="mb-2 block text-sm text-slate-400">Or select existing</label>
              <select
                value={selectedPatient ?? ''}
                onChange={(e) => setSelectedPatient(e.target.value ? Number(e.target.value) : null)}
                className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
              >
                <option value="">— Select —</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name || `Profile #${p.id}`} (Age: {p.age ?? 'N/A'})
                  </option>
                ))}
              </select>
            </div>
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-6">
            <h2 className="mb-4 font-semibold text-slate-100">Trial Protocol</h2>
            <button
              type="button"
              onClick={handleLoadSampleTrial}
              className="mb-4 rounded-lg border border-slate-600 bg-slate-700/50 px-3 py-2 text-sm text-slate-200 hover:bg-slate-600"
            >
              Load Sample Trial (Ondansetron/ECG)
            </button>
            <TrialUpload onUpload={handleUploadTrial} />
            <div className="mt-4">
              <label className="mb-2 block text-sm text-slate-400">Or select existing</label>
              <select
                value={selectedTrial ?? ''}
                onChange={(e) => setSelectedTrial(e.target.value ? Number(e.target.value) : null)}
                className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-slate-200"
              >
                <option value="">— Select —</option>
                {trials.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title || `Trial #${t.id}`}
                  </option>
                ))}
              </select>
            </div>
          </section>
        </div>

        <div className="mt-8 flex justify-center">
          <button
            onClick={handleAnalyze}
            disabled={!selectedPatient || !selectedTrial || loading}
            className="rounded-lg bg-clinical-600 px-6 py-3 font-medium text-white transition hover:bg-clinical-500 disabled:opacity-50 disabled:hover:bg-clinical-600"
          >
            {loading ? 'Analyzing…' : 'Run Eligibility Analysis'}
          </button>
        </div>

        {analysis && (
          <section className="mt-10">
            <EligibilitySummary analysis={analysis} />
          </section>
        )}
      </main>
    </div>
  )
}

export default App
