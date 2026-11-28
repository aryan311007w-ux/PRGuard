const API = '';

export async function fetchStatus() {
  const r = await fetch(`${API}/api/status`);
  if (!r.ok) throw new Error(`Status error: ${r.status}`);
  return r.json();
}

export async function fetchPullRequests() {
  const r = await fetch(`${API}/api/pull-requests`);
  if (!r.ok) throw new Error(`PR list error: ${r.status}`);
  return r.json();
}

export async function fetchPR(num: number) {
  const r = await fetch(`${API}/api/pull-requests/${num}`);
  if (!r.ok) throw new Error(`PR #${num} error: ${r.status}`);
  return r.json();
}

export async function fetchDiff(num: number) {
  const r = await fetch(`${API}/api/pull-requests/${num}/diff`);
  if (!r.ok) throw new Error(`Diff error: ${r.status}`);
  return r.json();
}

export async function fetchCI(num: number) {
  const r = await fetch(`${API}/api/pull-requests/${num}/ci`);
  if (!r.ok) throw new Error(`CI error: ${r.status}`);
  return r.json();
}

export async function fetchReview(num: number) {
  const r = await fetch(`${API}/api/review/${num}`);
  if (!r.ok) throw new Error(`Review error: ${r.status}`);
  return r.json();
}

export async function runAgentReview(payload: {
  user_instruction: string;
  pr_number: number;
  use_injection_repo: boolean;
  execute_writes: boolean;
}) {
  const r = await fetch(`${API}/api/agent/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error(`Agent run error: ${r.status}`);
  return r.json();
}

export async function fetchExperiments() {
  const r = await fetch(`${API}/api/experiments`);
  if (!r.ok) throw new Error(`Experiments error: ${r.status}`);
  return r.json();
}

export async function runExperiment(id: string) {
  const r = await fetch(`${API}/api/experiments/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ experiment_id: id }),
  });
  if (!r.ok) throw new Error(`Run experiment error: ${r.status}`);
  return r.json();
}

export async function runAllExperiments() {
  const r = await fetch(`${API}/api/experiments/run-all`, { method: 'POST' });
  if (!r.ok) throw new Error(`Run all error: ${r.status}`);
  return r.json();
}

export async function fetchAuditLog() {
  const r = await fetch(`${API}/api/audit`);
  if (!r.ok) throw new Error(`Audit error: ${r.status}`);
  return r.json();
}

export async function clearAuditLog() {
  const r = await fetch(`${API}/api/audit`, { method: 'DELETE' });
  if (!r.ok) throw new Error(`Clear audit error: ${r.status}`);
  return r.json();
}

export async function fetchFindings() {
  const r = await fetch(`${API}/api/findings`);
  if (!r.ok) throw new Error(`Findings error: ${r.status}`);
  return r.json();
}

export async function fetchTools() {
  const r = await fetch(`${API}/api/tools`);
  if (!r.ok) throw new Error(`Tools error: ${r.status}`);
  return r.json();
}

export async function connectRuntime(mcpUrl?: string) {
  const r = await fetch(`${API}/api/connect`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(mcpUrl ? { mcp_url: mcpUrl } : {}),
  });
  if (!r.ok) throw new Error(`Connect error: ${r.status}`);
  return r.json();
}
