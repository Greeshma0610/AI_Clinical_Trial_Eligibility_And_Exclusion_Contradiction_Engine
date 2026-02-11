import type { EligibilityAnalysis, EligibilityResult } from '../api'

interface Props {
  analysis: EligibilityAnalysis
}

function ResultBadge({ result }: { result: EligibilityResult }) {
  const isPass = result.passed === true
  const isFail = result.passed === false
  const isSilent = result.silent_exclusion

  return (
    <div
      className={`rounded-lg border px-3 py-2 ${
        isFail
          ? 'border-exclusion-500/50 bg-exclusion-500/10'
          : isPass
          ? 'border-clinical-500/50 bg-clinical-500/10'
          : 'border-slate-600 bg-slate-800/50'
      }`}
    >
      <div className="flex items-start gap-2">
        <span className="text-lg">
          {isFail ? '❌' : isPass ? '✅' : '⏳'}
        </span>
        <div>
          {isSilent && (
            <span className="mb-1 inline-block rounded bg-amber-500/20 px-2 py-0.5 text-xs font-medium text-amber-400">
              Silent exclusion trigger
            </span>
          )}
          <p className="text-slate-200">{result.message}</p>
          {result.criterion && (
            <p className="mt-1 text-sm text-slate-500">Criterion: {result.criterion}</p>
          )}
        </div>
      </div>
    </div>
  )
}

export function EligibilitySummary({ analysis }: Props) {
  const { is_eligible, inclusion_results, exclusion_results, silent_exclusions, ai_explanation } = analysis

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6">
      <div className="mb-6 flex items-center gap-4">
        <h2 className="text-xl font-semibold text-slate-100">Eligibility Summary</h2>
        <span
          className={`rounded-full px-4 py-1.5 text-sm font-medium ${
            is_eligible ? 'bg-clinical-500/20 text-clinical-400' : 'bg-exclusion-500/20 text-exclusion-400'
          }`}
        >
          {is_eligible ? 'Eligible' : 'Not Eligible'}
        </span>
      </div>

      {silent_exclusions.length > 0 && (
        <div className="mb-6">
          <h3 className="mb-3 font-semibold text-amber-400">⚠️ Silent Exclusion Triggers</h3>
          <div className="space-y-2">
            {silent_exclusions.map((r, i) => (
              <ResultBadge key={i} result={r} />
            ))}
          </div>
        </div>
      )}

      <div className="mb-6 grid gap-6 md:grid-cols-2">
        <div>
          <h3 className="mb-3 font-semibold text-clinical-400">Inclusion Criteria</h3>
          <div className="space-y-2">
            {inclusion_results.map((r, i) => (
              <ResultBadge key={i} result={r} />
            ))}
          </div>
        </div>
        <div>
          <h3 className="mb-3 font-semibold text-exclusion-400">Exclusion Criteria</h3>
          <div className="space-y-2">
            {exclusion_results.map((r, i) => (
              <ResultBadge key={i} result={r} />
            ))}
          </div>
        </div>
      </div>

      <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
        <h3 className="mb-2 font-semibold text-slate-200">AI Explanation</h3>
        <div className="whitespace-pre-wrap text-sm text-slate-300">{ai_explanation}</div>
      </div>
    </div>
  )
}
