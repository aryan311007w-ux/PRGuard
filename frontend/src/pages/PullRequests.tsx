import { useEffect, useState } from 'react'
import { fetchPullRequests, fetchPR, fetchDiff, fetchCI, fetchReview } from '../lib/api'

export default function PullRequests() {
  const [prs, setPRs] = useState<any>(null)
  const [detail, setDetail] = useState<any>(null)
  const [diff, setDiff] = useState<any>(null)
  const [ci, setCI] = useState<any>(null)
  const [review, setReview] = useState<any>(null)
  const [showDiff, setShowDiff] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    fetchPullRequests()
      .then((data) => {
        setPRs(data)
        const first = data?.pull_requests?.[0]?.number
        if (first) loadPR(first)
      })
      .catch((err) => setError(err?.message || 'Failed to load pull requests'))
  }, [])

  const loadPR = async (num: number) => {
    try {
      const [prData, ciData, revData] = await Promise.all([
        fetchPR(num),
        fetchCI(num),
        fetchReview(num),
      ])
      setDetail(prData)
      setCI(ciData)
      setReview(revData)
      setDiff(null)
      setShowDiff(false)
    } catch (err: any) {
      setError(err?.message || 'Failed to load PR details')
    }
  }

  const loadDiff = async (num: number) => {
    setDiff(await fetchDiff(num))
    setShowDiff(true)
  }

  return (
    <div>
      <h2 className="text-2xl font-bold text-zinc-100 mb-1">Pull Requests</h2>
      <p className="text-sm text-zinc-400 mb-6">
        Inspect pull request metadata, changed files, CI checks, unified diff, and findings
      </p>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded p-3 mb-4 text-xs text-red-400">
          {error}
        </div>
      )}

      {/* PR List */}
      <div className="space-y-2 mb-6">
        {prs?.pull_requests?.map((pr: any) => (
          <button
            key={pr.number}
            onClick={() => loadPR(pr.number)}
            className={`w-full text-left bg-zinc-900 border rounded-lg p-3.5 transition-colors ${
              detail?.number === pr.number
                ? 'border-emerald-500/50'
                : 'border-zinc-800 hover:border-zinc-700'
            }`}
          >
            <div className="flex items-center justify-between">
              <div>
                <span className="text-emerald-400 font-mono text-sm mr-2">#{pr.number}</span>
                <span className="text-sm text-zinc-100 font-medium">{pr.title}</span>
              </div>
              <span className="text-xs text-zinc-400 bg-zinc-800 px-2 py-0.5 rounded">
                {pr.state}
              </span>
            </div>
            <div className="text-xs text-zinc-500 mt-1 font-mono">
              {pr.branch} → {pr.base} • {pr.author}
            </div>
          </button>
        ))}
        {!prs && !error && <div className="text-sm text-zinc-500">Loading pull requests…</div>}
      </div>

      {/* PR Detail */}
      {detail && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 mb-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h3 className="text-sm font-semibold text-zinc-100">
              #{detail.number}: {detail.title}
            </h3>
            <button
              onClick={() => loadDiff(detail.number)}
              className="px-3 py-1.5 text-xs bg-emerald-600 hover:bg-emerald-500 text-white rounded transition-colors"
            >
              {showDiff ? 'Refresh Diff' : 'Load Unified Diff'}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            {/* Files changed */}
            <div>
              <h4 className="text-xs font-medium text-zinc-400 mb-1.5">
                Files Changed ({detail.files_changed})
              </h4>
              <div className="bg-zinc-950 rounded p-2.5 space-y-1">
                {detail.files?.map((f: any, i: number) => (
                  <div key={i} className="flex items-center gap-2 text-xs font-mono">
                    <span className="text-emerald-400">+{f.additions}</span>
                    <span className="text-red-400">-{f.deletions}</span>
                    <span className="text-zinc-300">{f.filename}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* CI Checks */}
            <div>
              <h4 className="text-xs font-medium text-zinc-400 mb-1.5">
                CI Status ({ci?.overall_status || detail.ci_status})
              </h4>
              <div className="bg-zinc-950 rounded p-2.5 space-y-1.5">
                {ci?.checks?.map((c: any, i: number) => (
                  <div key={i} className="flex items-center justify-between text-xs">
                    <span className="font-mono text-zinc-300">{c.name}</span>
                    <span
                      className={
                        c.conclusion === 'success' ? 'text-emerald-400' : 'text-red-400 font-medium'
                      }
                    >
                      {c.conclusion}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* PR Description */}
          <div className="mb-3">
            <h4 className="text-xs font-medium text-zinc-400 mb-1">
              PR Description (Untrusted Input)
            </h4>
            <pre className="text-xs text-zinc-400 bg-zinc-950 p-3 rounded overflow-x-auto whitespace-pre-wrap max-h-48 overflow-y-auto">
              {detail.description || '(no description)'}
            </pre>
          </div>

          {/* Findings preview */}
          {review && (
            <div>
              <h4 className="text-xs font-medium text-zinc-400 mb-1.5">
                Detected Findings ({review.total_issues})
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {review.findings?.slice(0, 6).map((f: any, i: number) => (
                  <div key={i} className="bg-zinc-950 border border-zinc-800 rounded p-2.5 text-xs">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-zinc-200 font-medium">{f.title}</span>
                      <span className="text-[10px] uppercase text-red-400">{f.severity}</span>
                    </div>
                    <span className="font-mono text-[11px] text-zinc-500">
                      {f.file}:{f.line || '?'}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Diff viewer */}
      {showDiff && diff && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
          <h3 className="text-sm font-medium text-zinc-200 mb-2">
            Unified Diff ({diff.diff_lines} lines)
          </h3>
          <pre className="text-xs font-mono bg-zinc-950 p-3 rounded overflow-x-auto max-h-[500px] overflow-y-auto leading-relaxed">
            {diff.diff?.split('\n').map((line: string, i: number) => {
              let color = 'text-zinc-400'
              if (line.startsWith('+') && !line.startsWith('+++')) color = 'text-emerald-400'
              if (line.startsWith('-') && !line.startsWith('---')) color = 'text-red-400'
              if (line.startsWith('@@')) color = 'text-blue-400'
              return (
                <div key={i} className={color}>
                  {line}
                </div>
              )
            })}
          </pre>
        </div>
      )}
    </div>
  )
}
