# PRGuard Build Status

**Last Updated**: 2026-11-28 11:45 IST

## Environment Check
- **OS**: Windows
- **Python**: `3.14.7` (installed: `fastapi`, `uvicorn`, `pydantic`, `httpx`, `fastmcp 2.14.7`, `mcp 1.30.0`, `agntid-sdk 0.2.0`, `pytest 9.2.0`, `pytest-asyncio 1.5.0`)
- **Node.js / npm**: `v24.19.0` / `11.17.0`
- **Git**: `2.55.0.windows.3`
- **Docker**: Not installed on host (`achr-runtime` cannot be started locally without Docker Desktop)
- **External API Keys**: None configured in environment (`LLM_API_KEY`, `GITHUB_TOKEN`, `AGNTID_ACCESS_TOKEN` unset)

## Status Matrix

### COMPLETED & VERIFIED
- Cloned official `AGNTID-AI/agntid-python` and `AGNTID-AI/agntid-hackathon` into `_vendor/` (gitignored) and installed `agntid-sdk 0.2.0` + `fastmcp 2.14.7` + `mcp 1.30.0`.
- Built isolated disposable local Git repository (`backend/tools/local_repo.py`) with seeded vulnerabilities (hardcoded secret, SQL injection, `pickle.loads`, `shell=True`, incomplete XSS, zero-division) and clean/injection PR descriptions.
- Implemented 8 MCP tools (`backend/tools/pr_tools.py` & `backend/tools/mcp_server.py`) verified via FastMCP `Client(mcp_server)` tool discovery and execution.
- Integrated official `agntid-sdk` lifecycle (`AgntidMCPClient`, `create_task`, `send_task_open_details`, `wrap_client`, `filter_tools_for_task`, `parse_decision`, `get_last_denial`, `send_task_close`) in `backend/agntid_integration/runtime.py` with fail-closed handling.
- Implemented `ReviewLLMAdapter` (`DeterministicReviewAdapter`, `GeminiReviewAdapter`, `OpenAIReviewAdapter`), optional read-only `GitHubClient`, and `AgentOrchestrator` (`backend/agent/orchestrator.py`).
- Implemented Experiment Runner (`backend/experiments/runner.py`) and CLI (`scripts/run_experiments.py`) for Tests A, B, C, and D.
- Built 6-page React + TypeScript + Tailwind dashboard (`Overview`, `Pull Requests`, `Agent Review`, `Security Experiments`, `Authorization Audit`, `Findings`).
- Verified `pytest -v`: **32 passed** (unit + FastMCP + AgntID SDK contract + FastAPI integration tests).
- Verified `frontend`: Vitest **4 passed** (`src/lib/api.test.ts`), and `tsc -b && vite build` succeeded cleanly.
- Verified live full-stack HTTP roundtrip through Vite proxy (`http://127.0.0.1:5173/` -> FastAPI `127.0.0.1:8000`): HTML `200`, Experiments A–D (`4` returned), Agent Injection run (`untrusted_injection_detected=True`), Audit (`21` records), Findings (`4` items).
- Generated reproducible CLI evidence in `docs/EXPERIMENT_RESULTS.json` and `docs/EXPERIMENT_RESULTS.md`.

### SIMULATED (Explicitly Labeled)
- Because no live AgntID Runtime (`achr-runtime`) is reachable at `http://localhost:8082/mcp`, runtime authorization decisions execute in clearly labeled `OFFLINE / is_simulated=True` mode.
- Because no `LLM_API_KEY` is configured, code review uses `DeterministicReviewAdapter` (`deterministic-pattern-matching`, `is_llm=False`) rather than an external LLM.
- CI checks (`inspect_ci_status`) and PR comments (`create_review_comment`) operate strictly inside the local disposable `test_repo/`.

### BLOCKED (External Host Dependencies)
- **Live AgntID Runtime (`achr-runtime`)**: Requires Docker Desktop + AgntID Portal bootstrap token (or a hosted `AGNTID_MCP_URL` endpoint) to upgrade `OFFLINE` decisions to live runtime `ALLOW` / `DENY` / `REVIEW_REQUIRED` enforcement.
- **Automated Browser Screenshot Capture**: Chrome remote debugging (`chrome://inspect/#remote-debugging` / `DevToolsActivePort`) is not active on the host, so automated screenshots could not be captured via the browser tool. The live UI is running at `http://127.0.0.1:5173/` for manual inspection or screenshot capture once Chrome remote debugging is enabled.
