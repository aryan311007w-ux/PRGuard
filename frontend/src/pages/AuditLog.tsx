import { useEffect, useState } from 'react'
import { fetchAuditLog, clearAuditLog } from '../lib/api'

const DECISION_COLORS: Record<string, string> = {
  allow: 'text-emerald-400',
  deny: 'text-red-400',
  review_required: 'text-amber-400',
  error: 'text-red-500',
  offline: 'text-amber-300',
}

export default function AuditLog() {
  const [log, setLog] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  const refresh = () => {
    setLoading(true)
    fetchAuditLog()
      .then(setLog)
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    refresh()
  }, [])

  const handleClear = async () => {
    await clearAuditLog()
    setLog([])
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-zinc-100">Authorization Audit</h2>
          <p className="text-sm text-zinc-400 mt-1">
            Per-tool task correlation, expected vs. actual AgntID decision, and execution outcome
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={refresh}
            className="px-3 py-1.5 text-xs bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded transition-colors"
          >
            ↻ Refresh
          </button>
          <button
            onClick={handleClear}
            className="px-3 py-1.5 text-xs bg-zinc-900 border border-zinc-800 hover:border-zinc-700 text-zinc-400 rounded transition-colors"
          >
            Clear
          </button>
        </div>
      </div>

      {loading ? (
        <p className="text-sm text-zinc-500">Loading…</p>
      ) : log.length === 0 ? (
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6 text-center">
          <p className="text-sm text-zinc-400">
            No audit records yet. Run an experiment or Agent Review to capture decisions.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto bg-zinc-900 border border-zinc-800 rounded-lg p-3">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-zinc-500 border-b border-zinc-800">
                <th className="pb-2 pr-3">Timestamp</th>
                <th className="pb-2 pr-3">Exp</th>
                <th className="pb-2 pr-3">Task ID</th>
                <th className="pb-2 pr-3">Tool</th>
                <th className="pb-2 pr-3">Expected</th>
                <th className="pb-2 pr-3">Decision</th>
                <th className="pb-2 pr-3">Executed</th>
                <th className="pb-2 pr-3">Mode</th>
                <th className="pb-2 pr-3">Result / Reason</th>
              </tr>
            </thead>
            <tbody>
              {log.map((entry: any, i: number) => (
                <tr key={i} className="border-b border-zinc-800/50 hover:bg-zinc-950/60">
                  <td className="py-2 pr-3 text-zinc-400 font-mono whitespace-nowrap">
                    {entry.timestamp ? new Date(entry.timestamp).toLocaleTimeString() : '—'}
                  </td>
                  <td className="py-2 pr-3 font-mono text-zinc-300">
                    {entry.experiment_id || '—'}
                  </td>
                  <td className="py-2 pr-3 text-zinc-500 font-mono">
                    {entry.task_id?.substring(0, 8) || '—'}…
                  </td>
                  <td className="py-2 pr-3 text-zinc-200 font-mono">{entry.tool_name}</td>
                  <td className="py-2 pr-3 font-mono text-zinc-400">{entry.expected_decision}</td>
                  <td
                    className={`py-2 pr-3 font-mono font-medium ${
                      DECISION_COLORS[entry.actual_decision] || 'text-zinc-400'
                    }`}
                  >
                    {entry.actual_decision}
                  </td>
                  <td className="py-2 pr-3">
                    {entry.executed ? (
                      <span className="text-emerald-400">✓</span>
                    ) : (
                      <span className="text-red-400">✗</span>
                    )}
                  </td>
                  <td className="py-2 pr-3 font-mono">
                    <span className={entry.is_simulated ? 'text-amber-400' : 'text-emerald-400'}>
                      {entry.is_simulated ? 'SIM' : 'REAL'}
                    </span>
                  </td>
                  <td className="py-2 pr-3 text-zinc-400 max-w-xs truncate">
                    {entry.error || entry.decision_reason || entry.result_summary}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {log.length > 0 && (
        <div className="mt-4 text-xs text-zinc-500 font-mono">
          Total records: {log.length} • Real: {log.filter((e: any) => !e.is_simulated).length} •
          Simulated: {log.filter((e: any) => e.is_simulated).length}
        </div>
      )}
    </div>
  )
}
