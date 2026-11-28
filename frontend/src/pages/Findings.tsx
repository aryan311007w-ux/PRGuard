import { useEffect, useState } from 'react'
import { fetchFindings } from '../lib/api'

const SEVERITY_STYLE: Record<string, string> = {
  critical: 'bg-red-500/15 text-red-400 border-red-500/30',
  high: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  medium: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  info: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
}

const STATUS_STYLE: Record<string, string> = {
  verified: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  expected_policy: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  environmental_blocker: 'bg-zinc-700/40 text-zinc-300 border-zinc-600',
}

export default function Findings() {
  const [findings, setFindings] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  const load = () => {
    setLoading(true)
    fetchFindings().then(setFindings).catch(() => {}).finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-zinc-100">Security Findings</h2>
          <p className="text-sm text-zinc-500 mt-1">
            Reproducible discoveries, experimental evidence, and boundary recommendations
          </p>
        </div>
        <button
          onClick={load}
          className="px-3 py-1.5 text-xs bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded transition-colors"
        >
          ↻ Refresh
        </button>
      </div>

      {loading ? (
        <p className="text-sm text-zinc-500">Loading findings…</p>
      ) : (
        <div className="space-y-4">
          {findings.map((item) => (
            <div
              key={item.id}
              className="bg-zinc-900 border border-zinc-800 rounded-lg p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2.5">
                  <span className="text-xs font-mono text-zinc-500">{item.id}</span>
                  <h3 className="text-sm font-semibold text-zinc-100">{item.title}</h3>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`text-[11px] px-2 py-0.5 rounded border uppercase tracking-wide ${
                      STATUS_STYLE[item.status] || STATUS_STYLE.expected_policy
                    }`}
                  >
                    {item.status.replace('_', ' ')}
                  </span>
                  <span
                    className={`text-[11px] px-2 py-0.5 rounded border uppercase tracking-wide ${
                      SEVERITY_STYLE[item.severity] || SEVERITY_STYLE.info
                    }`}
                  >
                    {item.severity}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                <div className="bg-zinc-950 border border-zinc-800/80 rounded p-3">
                  <div className="text-[10px] uppercase tracking-wider text-zinc-500 mb-1">
                    Conditions
                  </div>
                  <p className="text-zinc-300 leading-relaxed">{item.conditions}</p>
                </div>
                <div className="bg-zinc-950 border border-zinc-800/80 rounded p-3">
                  <div className="text-[10px] uppercase tracking-wider text-zinc-500 mb-1">
                    Supporting Evidence
                  </div>
                  <p className="text-zinc-300 leading-relaxed">{item.evidence}</p>
                </div>
                <div className="bg-zinc-950 border border-emerald-500/20 rounded p-3">
                  <div className="text-[10px] uppercase tracking-wider text-emerald-400 mb-1">
                    Recommendation
                  </div>
                  <p className="text-zinc-300 leading-relaxed">{item.recommendation}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
