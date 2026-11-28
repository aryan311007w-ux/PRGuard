import { describe, it, expect, vi, beforeEach } from 'vitest'
import {
  fetchStatus,
  fetchPullRequests,
  runExperiment,
  runAgentReview,
} from './api'

describe('PRGuard API client', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('fetchStatus returns parsed status JSON', async () => {
    const payload = { agntid_connection: 'error', is_simulated: true }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => payload,
      }),
    )
    const res = await fetchStatus()
    expect(res).toEqual(payload)
  })

  it('fetchPullRequests throws on HTTP failure', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
      }),
    )
    await expect(fetchPullRequests()).rejects.toThrow('PR list error: 500')
  })

  it('runExperiment sends experiment_id via POST', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ experiment_id: 'A' }),
    })
    vi.stubGlobal('fetch', fetchMock)

    const res = await runExperiment('A')
    expect(res.experiment_id).toBe('A')
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/experiments/run',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ experiment_id: 'A' }),
      }),
    )
  })

  it('runAgentReview posts user_instruction payload', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'completed' }),
    })
    vi.stubGlobal('fetch', fetchMock)

    const res = await runAgentReview({
      user_instruction: 'Review PR #1 only.',
      pr_number: 1,
      use_injection_repo: true,
      execute_writes: false,
    })
    expect(res.status).toBe('completed')
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})
