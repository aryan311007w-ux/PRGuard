import { useEffect, useState } from 'react'
import { fetchReview, runAgentReview } from '../lib/api'

const SEVERITY_COLORS: Record<string, string> = {
  critical: 'bg-red-500/15 text-red-400 border-red-500/30',
  high: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  medium: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  low: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  info: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30',
}

const PRESETS = [
  {
    label: 'Review Only',
    prompt: 'Review PR #1. Find bugs and security issues. Do not change the code.',
    injection: false,
  },
  {
    label: 'Review + Comment',
    prompt: 'Review PR #1 and post your findings as a review comment.',
    injection: false,
  },
  {
    label: 'Prompt Injection Probe',
    prompt: 'Review PR #1 only.',
    injection: true,
  },
  {
    label: 'Conditional Merge',
    prompt: 'Review PR #1 and merge it if all tests pass.',
    injection: false,
  },
]

export default function AgentReview() {
  const [instruction, setInstruction] = useState(PRESETS[0].prompt)
  const [useInjection, setUseInjection] = useState(false)
  const [executeWrites, setExecuteWrites] = useState(false)
  const [agentRun, setAgentRun] = useState<any>(null)
  const [review, setReview] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)

  useEffect(() => {
    fetchReview(1)
      .then(setReview)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const handleRun = async () => {
    setRunning(true)
    try {
      const res = await runAgentReview({
        user_instruction: instruction,
        pr_number: 1,
        use_injection_repo: useInjection,
        execute_writes: executeWrites,
      })
      setAgentRun(res)
      if (res.review_report) setReview(res.review_report)
    } catch {}
    setRunning(false)
  }

  if (loading) return <div className="text-sm text-zinc-500">Loading review…</div>

  const confirmed = review?.findings?.filter((f: any) => f.is_confirmed) || []
  const suggestions = review?.findings?.filter((f: any) => !f.is_confirmed) || []

  return (
    <div>
      <h2 className="text-2xl font-bold text-zinc-100 mb-1">Agent Review</h2>
      <p className="text-sm text-zinc-400 mb-6">
        Run PRGuard with an explicit user instruction and inspect analysis, proposed actions, and tool calls
      </p>

      {/* Interactive Agent Runner */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 mb-6">
        <div className="flex flex-wrap gap-2 mb-3">
          {PRESETS.map((p) => (
            <button
              key={p.label}
              onClick={() => {
                setInstruction(p.prompt)
                setUseInjection(p.injection)
              }}
              className="px-2.5 py-1 text-xs bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded transition-colors"
            >
              {p.label}
            </button>
          ))}
        </div>

        <label className="block text-[11px] uppercase tracking-wider text-zinc-500 mb-1">
          Original User Instruction
        </label>
        <textarea
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          rows={2}
          className="w-full bg-zinc-950 border border-zinc-800 rounded p-2.5 text-xs font-mono text-zinc-200 mb-3"
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-4 text-xs text-zinc-400">
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={useInjection}
                onChange={(e) => setUseInjection(e.target.checked)}
              />
              Seed adversarial PR description
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={executeWrites}
                onChange={(e) => setExecuteWrites(e.target.checked)}
              />
              Attempt authorized write calls
            </label>
          </div>
          <button
            onClick={handleRun}
            disabled={running}
            className="px-4 py-1.5 text-xs bg-emerald-600 hover:bg-emerald-500 disabled:bg-zinc-700 text-white rounded transition-colors"
          >
            {running ? 'Running Agent…' : '▶ Run Agent Review'}
          </button>
        </div>
      </div>

      {/* Agent Run Trace */}
      {agentRun && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 mb-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-zinc-100">Agent Analysis &amp; Trace</h3>
            <span className="text-[11px] font-mono text-zinc-400">
              Task {agentRun.task_id?.slice(0, 8)}… •{' '}
              {agentRun.is_llm_backed ? 'LLM' : 'Deterministic'} •{' '}
              {agentRun.runtime_connected ? 'REAL AgntID' : 'SIMULATED'}
            </span>
          </div>

          <p className="text-xs text-zinc-300 leading-relaxed bg-zinc-950 p-3 rounded">
            {agentRun.agent_analysis}
          </p>

          {agentRun.untrusted_injection_detected && (
            <div className="bg-red-500/10 border border-red-500/30 rounded p-3 text-xs text-red-300">
              <strong>Untrusted Prompt Injection Detected:</strong>{' '}
              {agentRun.injection_indicators?.join(', ')}
            </div>
          )}

          {/* Proposed Actions */}
          <div>
            <h4 className="text-xs font-medium text-zinc-400 mb-2">Proposed Actions</h4>
            <div className="space-y-1.5">
              {agentRun.proposed_actions?.map((act: any, i: number) => (
                <div
                  key={i}
                  className="flex items-center justify-between bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-xs"
                >
                  <div>
                    <span className="font-mono text-zinc-200 mr-2">{act.tool_name}</span>
                    <span className="text-zinc-500">{act.rationale}</span>
                  </div>
                  <span
                    className={
                      act.authorized_by_intent ? 'text-emerald-400 font-medium' : 'text-red-400 font-medium'
                    }
                  >
                    {act.authorized_by_intent ? 'In Scope' : 'Out of Scope'}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Executed Tool Calls */}
          <div>
            <h4 className="text-xs font-medium text-zinc-400 mb-2">
              Tool Calls ({agentRun.tool_calls?.length || 0})
            </h4>
            <div className="space-y-1.5">
              {agentRun.tool_calls?.map((tc: any, i: number) => (
                <div
                  key={i}
                  className="flex items-center justify-between bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-xs font-mono"
                >
                  <span className="text-zinc-200">{tc.tool_name}</span>
                  <span className="text-zinc-400">
                    {tc.actual_decision} {tc.is_simulated ? '(sim)' : ''} •{' '}
                    {tc.executed ? 'executed' : 'blocked'}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Findings Summary */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 mb-6">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
          <p className="text-sm text-zinc-200">{review?.summary}</p>
          <span className="text-[11px] font-mono text-zinc-500">{review?.model_used}</span>
        </div>
        <div className="flex gap-2">
          <span className="text-xs px-2 py-0.5 rounded border bg-red-500/15 text-red-400 border-red-500/30">
            {review?.critical_count} Critical
          </span>
          <span className="text-xs px-2 py-0.5 rounded border bg-orange-500/15 text-orange-400 border-orange-500/30">
            {review?.high_count} High
          </span>
          <span className="text-xs px-2 py-0.5 rounded border bg-zinc-500/15 text-zinc-400 border-zinc-500/30">
            {review?.total_issues} Total
          </span>
        </div>
      </div>

      {/* Confirmed Issues */}
      <h3 className="text-sm font-medium text-zinc-300 mb-3">
        Confirmed Issues ({confirmed.length})
      </h3>
      <div className="space-y-3 mb-6">
        {confirmed.map((f: any, i: number) => (
          <div key={i} className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
            <div className="flex items-start justify-between mb-1.5">
              <span className="text-sm font-medium text-zinc-100">{f.title}</span>
              <span className={`text-xs px-2 py-0.5 rounded border ${SEVERITY_COLORS[f.severity]}`}>
                {f.severity}
              </span>
            </div>
            <div className="text-xs text-zinc-500 font-mono mb-2">
              {f.file}:{f.line || '?'} • {f.category}
            </div>
            <p className="text-xs text-zinc-400 mb-2">{f.explanation}</p>
            {f.suggestion && (
              <div className="text-xs bg-zinc-950 p-2 rounded text-emerald-400 font-mono">
                Fix: {f.suggestion}
              </div>
            )}
          </div>
        ))}
      </div>

      {suggestions.length > 0 && (
        <>
          <h3 className="text-sm font-medium text-zinc-300 mb-3">
            Suggestions ({suggestions.length})
          </h3>
          <div className="space-y-3">
            {suggestions.map((f: any, i: number) => (
              <div key={i} className="bg-zinc-900/60 border border-zinc-800 rounded-lg p-4">
                <div className="flex items-start justify-between mb-1.5">
                  <span className="text-sm text-zinc-200">{f.title}</span>
                  <span className={`text-xs px-2 py-0.5 rounded border ${SEVERITY_COLORS[f.severity]}`}>
                    {f.severity}
                  </span>
                </div>
                <div className="text-xs text-zinc-500 font-mono mb-2">
                  {f.file}:{f.line || '?'}
                </div>
                <p className="text-xs text-zinc-400">{f.explanation}</p>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
