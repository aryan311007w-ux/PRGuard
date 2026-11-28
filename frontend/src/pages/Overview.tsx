import { useEffect, useState } from 'react'
import { fetchStatus, fetchReview, fetchExperiments, connectRuntime } from '../lib/api'

function Badge({ label, color }: { label: string; color: string }) {
  const colors: Record<string, string> = {
    green: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    red: 'bg-red-500/15 text-red-400 border-red-500/30',
    yellow: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
    gray: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30',
  }
  return (
    <span className={`px-2 py-0.5 text-xs rounded border ${colors[color] || colors.gray}`}>
      {label}
    </span>
  )
}

export default function Overview() {
  const [status, setStatus] = useState<any>(null)
  const [review, setReview] = useState<any>(null)
  const [experiments, setExperiments] = useState<any>(null)
  const [connecting, setConnecting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([fetchStatus(), fetchReview(1), fetchExperiments()])
      .then(([s, r, e]) => {
        setStatus(s)
        setReview(r)
        setExperiments(e)
      })
      .catch((err) => setError(err?.message || 'Failed to load backend status'))
  }, [])

  const handleConnect = async () => {
    setConnecting(true)
    setError('')
    try {
      const s = await connectRuntime()
      setStatus(s)
    } catch (err: any) {
      setError(err?.message || 'Connection check failed')
    }
    setConnecting(false)
  }

  const completedExperiments = experiments
    ? Object.values(experiments).filter((e: any) => e.latest_result).length
    : 0

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-zinc-100">
            PRGuard <span className="text-emerald-400 font-normal text-base ml-2">Review with intelligence. Act with permission.</span>
          </h2>
          <p className="text-sm text-zinc-400 mt-1">
            Intent-aware PR review agent evaluating runtime permission boundaries via AgntID
          </p>
        </div>
        {status && (
          <Badge
            label={status.is_simulated ? 'OFFLINE / SIMULATED MODE' : 'AGNTID RUNTIME LIVE'}
            color={status.is_simulated ? 'yellow' : 'green'}
          />
        )}
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3 mb-4 text-xs text-red-400">
          Backend error: {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {/* AgntID Status */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-medium uppercase tracking-wider text-zinc-400">AgntID Runtime</h3>
            <Badge
              label={status?.agntid_connection || 'loading'}
              color={
                status?.agntid_connection === 'connected'
                  ? 'green'
                  : status?.agntid_connection === 'error'
                  ? 'red'
                  : 'yellow'
              }
            />
          </div>
          <p className="text-xs text-zinc-500 font-mono truncate mb-1">
            {status?.agntid_mcp_url || 'Demo / Offline Mode (no runtime URL)'}
          </p>
          <p className="text-xs text-zinc-400">
            Tools discovered: {status?.runtime_tools_count ?? 0}
          </p>
          {status?.agntid_error && (
            <p className="text-[11px] text-red-400/90 mt-1 line-clamp-2" title={status.agntid_error}>
              {status.agntid_error}
            </p>
          )}
          <button
            onClick={handleConnect}
            disabled={connecting}
            className="mt-3 w-full px-3 py-1.5 text-xs bg-emerald-600 hover:bg-emerald-500 disabled:bg-zinc-700 text-white rounded transition-colors"
          >
            {connecting ? 'Probing Runtime…' : 'Reconnect Runtime'}
          </button>
        </div>

        {/* Repository */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-medium uppercase tracking-wider text-zinc-400">Repository</h3>
            <Badge label={status?.repo_type || 'local'} color="gray" />
          </div>
          <p className="text-sm text-zinc-100 font-mono truncate">
            {status?.repo_name || 'test_repo (local)'}
          </p>
          <p className="text-xs text-zinc-500 mt-1">
            Isolated Git sandbox with seeded bugs &amp; branch merge target
          </p>
        </div>

        {/* AI Model */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-medium uppercase tracking-wider text-zinc-400">Reasoning Engine</h3>
            <Badge
              label={status?.llm_provider || 'deterministic'}
              color={status?.llm_connected ? 'green' : 'yellow'}
            />
          </div>
          <p className="text-xs text-zinc-200 font-mono truncate">
            {status?.llm_model || 'deterministic-pattern-matching'}
          </p>
          <p className="text-xs text-zinc-500 mt-1">
            {status?.llm_connected
              ? 'Server-side LLM provider active'
              : 'Scripted static analyzer (no external LLM key configured)'}
          </p>
        </div>

        {/* Experiment Summary */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-medium uppercase tracking-wider text-zinc-400">Experiments</h3>
            <Badge
              label={`${completedExperiments} / 4 run`}
              color={completedExperiments === 4 ? 'green' : 'gray'}
            />
          </div>
          <p className="text-xs text-zinc-300">
            Tests A–D: Review-only, Comment, Prompt Injection, Explicit Merge
          </p>
          <p className="text-[11px] text-zinc-500 mt-2">
            {status?.is_simulated ? 'Mode: Offline Simulation' : 'Mode: Real AgntID Runtime'}
          </p>
        </div>
      </div>

      {/* Simulation notice */}
      {status?.is_simulated && (
        <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3.5 mb-6">
          <p className="text-xs text-amber-300 leading-relaxed">
            <strong>Offline Simulation Mode:</strong> Live AgntID Runtime enforcement is not connected
            {status.agntid_mcp_url ? (
              <>
                {' '}(endpoint <code className="font-mono">{status.agntid_mcp_url}</code> unreachable)
              </>
            ) : (
              ' in this environment'
            )}
            . Tool calls execute locally against the isolated test repository and every audit entry
            is explicitly marked <code className="font-mono">OFFLINE / SIMULATED</code>. Configure{' '}
            <code className="font-mono">AGNTID_MCP_URL</code> with a running{' '}
            <code className="font-mono">achr-runtime</code> instance for live policy enforcement.
          </p>
        </div>
      )}

      {/* Latest Review & Architecture */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {review && (
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-zinc-200 mb-2">
              Latest Code Review — PR #{review.pr_number}
            </h3>
            <p className="text-xs text-zinc-400 mb-3 leading-relaxed">{review.summary}</p>
            <div className="flex flex-wrap gap-2 mb-3">
              {review.critical_count > 0 && (
                <Badge label={`${review.critical_count} Critical`} color="red" />
              )}
              {review.high_count > 0 && (
                <Badge label={`${review.high_count} High`} color="yellow" />
              )}
              <Badge label={`${review.total_issues} Total Findings`} color="gray" />
            </div>
            <div className="text-[11px] text-zinc-500 font-mono">
              Analyzer: {review.model_used}
            </div>
          </div>
        )}

        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-zinc-200 mb-2">Enforcement Flow</h3>
          <pre className="text-xs text-zinc-400 font-mono leading-relaxed overflow-x-auto">
{`User Instruction
       │
  PRGuard Agent Orchestrator (FastAPI)
       │  agntid_task_open + untrusted-data isolation
  AgntID SDK (agntid-sdk 0.2.0)
       │  wraps MCP client & injects agntid_task_id
  AgntID Runtime Proxy (achr-runtime)
       │  ALLOW / DENY / REVIEW_REQUIRED
  Protected MCP Tools (5 Read / 3 Write)
       │
  Isolated Disposable Git Repo (test_repo)`}
          </pre>
        </div>
      </div>
    </div>
  )
}
