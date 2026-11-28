# PRGuard Build Status

**Last Updated**: 2026-11-28 12:06 IST

## Environment Check
- **OS**: Windows
- **Python**: `3.14.7` (`fastapi`, `uvicorn`, `pydantic`, `httpx`, `fastmcp 2.14.7`, `mcp 1.30.0`, `agntid-sdk 0.2.0`, `pytest 9.2.0`, `pytest-asyncio 1.5.0`)
- **Node.js / npm**: `v24.19.0` / `11.17.0` (`vitest 3.2.7`, `vite 6.4.6`)
- **Git**: `2.55.0.windows.3` (repo initialized on `main`, pushed to `https://github.com/aryan311007w-ux/PRGuard`)
- **Docker / Render CLI**: Not installed locally

## Status Matrix

### COMPLETED & VERIFIED
- Verified `python -m pytest -v`: **32 passed** (unit + FastMCP server + `agntid-sdk` contract + FastAPI API/SPA routes).
- Verified `frontend`: `npm test` (Vitest **4 passed**) and `npm run build` (`tsc -b && vite build`) succeeded cleanly.
- Verified single-service production mode (`PRGUARD_DEMO_MODE=true uvicorn backend.server:app`): `/health`, `/`, `/pulls`, `/review`, `/experiments`, `/audit`, `/findings`, and `/api/*` all serve `200 OK` with SPA refresh support and zero hardcoded localhost URLs.
- Audited repository for secrets: `.env` absent, `.env.example` placeholder-only, `_vendor/`, `node_modules/`, `test_repo/` gitignored.
- Created public GitHub repository and pushed `main`: https://github.com/aryan311007w-ux/PRGuard
- Prepared Render Blueprint deployment ([render.yaml](render.yaml), multi-stage [Dockerfile](Dockerfile), [requirements.txt](requirements.txt), [.dockerignore](.dockerignore)) defaulting to `PRGUARD_DEMO_MODE=true`.
- Prepared 3-minute demonstration script ([VIDEO_FINAL_SCRIPT.md](VIDEO_FINAL_SCRIPT.md)) and submission document ([SUBMISSION.md](SUBMISSION.md)).

### SIMULATED (Explicitly Labeled)
- **AgntID Runtime (`OFFLINE / is_simulated=True`)**: No live `achr-runtime` instance or hosted `AGNTID_MCP_URL` is configured. All tool-call records are marked `offline` / `SIM` and never misrepresented as real AgntID policy decisions.
- **Deterministic Code Review (`deterministic-pattern-matching`)**: Used when no backend `LLM_API_KEY` is configured (`GeminiReviewAdapter` and `OpenAIReviewAdapter` remain ready via env vars).
- **Isolated Local Sandbox (`test_repo/`)**: All write tools (`create_review_comment`, `apply_test_patch`, `merge_test_branch`) affect only the ephemeral local `test_repo/`.

### BLOCKED (External Host Dependencies / Logins)
- **Live AgntID Runtime (`achr-runtime`)**: Requires Docker Desktop + AgntID Portal bootstrap token (or a hosted `AGNTID_MCP_URL`).
- **Automated Render Cloud Deployment & Browser Verification**: Render CLI/API token is not configured locally and Chrome remote debugging (`DevToolsActivePort`) is not active, so Render Blueprint deployment requires connecting your GitHub repo inside the Render Dashboard (or enabling Chrome remote debugging so I can complete it).
