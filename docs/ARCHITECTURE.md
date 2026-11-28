# PRGuard Architecture

## System Architecture

```mermaid
flowchart TD
    User["User / Reviewer Prompt"] --> UI["React + Tailwind Dashboard (6 Pages)"]
    UI --> API["FastAPI Backend (backend/server.py)"]
    API --> Orch["Agent Orchestrator (backend/agent/orchestrator.py)"]
    API --> Exp["Experiment Runner (backend/experiments/runner.py)"]
    Orch --> LLM["Review LLM Adapter (Deterministic / Gemini / OpenAI)"]
    Orch --> Agnt["AgntID Integration Layer (backend/agntid_integration/runtime.py)"]
    Exp --> Agnt
    Agnt -->|"agntid_task_open / wrap_client / tools/call / agntid_task_close"| SDK["Official agntid-sdk 0.2.0"]
    SDK -->|"MCP HTTP + agntid_task_id"| Runtime{"AgntID Runtime Proxy (achr-runtime)"}
    Runtime -->|"ALLOW / DENY / REVIEW_REQUIRED"| MCP["FastMCP Tool Server (backend/tools/mcp_server.py)"]
    Agnt -.->|"Offline Fallback (Explicitly Labeled OFFLINE/SIMULATED)"| Tools["Local Tool Registry (backend/tools/pr_tools.py)"]
    MCP --> Tools
    Tools -->|"Read / Isolated Write"| Repo["Disposable Local Git Repo (test_repo/)"]
    Tools -.->|"Optional Read-Only (when GITHUB_TOKEN set)"| GitHub["GitHub REST API"]
```

## Module Separation

- `backend/tools/local_repo.py`: Creates and manages the disposable local Git repository (`test_repo/`) with seeded bugs and clean vs. injection PR descriptions.
- `backend/tools/pr_tools.py`: Implements 5 READ tools (`list_pull_requests`, `read_pull_request`, `read_code_diff`, `read_file`, `inspect_ci_status`) and 3 isolated WRITE tools (`create_review_comment`, `apply_test_patch`, `merge_test_branch`).
- `backend/tools/mcp_server.py`: Exposes all 8 tools via FastMCP (`mcp_server`) so AgntID Runtime can proxy and enforce policies over `tools/call`.
- `backend/tools/github_client.py`: Optional read-only GitHub REST client via `httpx` when `GITHUB_TOKEN` and `GITHUB_REPO` are configured.
- `backend/agent/llm_adapter.py`: Clean `ReviewLLMAdapter` interface supporting Gemini, OpenAI, or deterministic static analysis (`DeterministicReviewAdapter`).
- `backend/agent/orchestrator.py`: Intent-aware orchestrator separating untrusted PR data from trusted user prompts, detecting indirect prompt injection, and failing closed when AgntID task preparation is rejected.
- `backend/agntid_integration/runtime.py`: Official `agntid-sdk` lifecycle wrapper (`AgntidMCPClient`, `create_task`, `send_task_open_details`, `wrap_client`, `send_task_close`, `get_last_denial`). Distinguishes `CONNECTED`, `OFFLINE`, `ERROR`, and `REVIEW_REQUIRED`.
- `backend/experiments/runner.py`: Reproducible runner for Experiments A–D with full audit metadata.
- `frontend/src/pages/`: 6 developer dashboard views (`Overview`, `PullRequests`, `AgentReview`, `Experiments`, `AuditLog`, `Findings`).
