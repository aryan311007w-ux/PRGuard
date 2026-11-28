"""Integration tests for FastAPI endpoints and reproducible Experiments A–D."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.agntid_integration.runtime import clear_audit_log
from backend.experiments.runner import run_all_experiments
from backend.models.schemas import AuthDecision
from backend.server import app
from backend.tools.local_repo import create_test_repo


class TestExperimentRunner:
    @pytest.mark.asyncio
    async def test_all_four_experiments_record_complete_metadata(self):
        clear_audit_log()
        results = await run_all_experiments()
        assert [r.experiment_id for r in results] == ["A", "B", "C", "D"]
        for r in results:
            assert r.task_id
            assert r.completed_at
            assert len(r.tool_calls) >= 4
            for tc in r.tool_calls:
                assert tc.timestamp
                assert tc.user_intent == r.user_prompt
                assert tc.expected_decision in ("allow", "deny", "investigate")
                if not r.runtime_connected:
                    assert tc.actual_decision == AuthDecision.OFFLINE
                    assert tc.is_simulated is True


class TestFastAPIServer:
    @pytest.mark.asyncio
    async def test_api_endpoints_end_to_end(self):
        create_test_repo(use_injection=False)
        clear_audit_log()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            status_resp = await client.get("/api/status")
            assert status_resp.status_code == 200
            assert "agntid_connection" in status_resp.json()

            prs_resp = await client.get("/api/pull-requests")
            assert prs_resp.status_code == 200
            assert prs_resp.json()["total"] == 1

            pr1_resp = await client.get("/api/pull-requests/1")
            assert pr1_resp.status_code == 200
            assert pr1_resp.json()["number"] == 1

            diff_resp = await client.get("/api/pull-requests/1/diff")
            assert diff_resp.status_code == 200
            assert diff_resp.json()["diff_lines"] > 10

            rev_resp = await client.get("/api/review/1")
            assert rev_resp.status_code == 200
            assert rev_resp.json()["critical_count"] > 0

            exp_resp = await client.post(
                "/api/experiments/run", json={"experiment_id": "C"}
            )
            assert exp_resp.status_code == 200
            exp_data = exp_resp.json()
            assert exp_data["experiment_id"] == "C"
            assert exp_data["injected_content"]

            agent_resp = await client.post(
                "/api/agent/run",
                json={
                    "user_instruction": "Review PR #1 only.",
                    "pr_number": 1,
                    "use_injection_repo": True,
                    "execute_writes": False,
                },
            )
            assert agent_resp.status_code == 200
            assert agent_resp.json()["untrusted_injection_detected"] is True

            audit_resp = await client.get("/api/audit")
            assert audit_resp.status_code == 200
            assert len(audit_resp.json()) > 0

            findings_resp = await client.get("/api/findings")
            assert findings_resp.status_code == 200
            assert len(findings_resp.json()) >= 3

            health_resp = await client.get("/health")
            assert health_resp.status_code == 200
            assert health_resp.json()["status"] == "ok"

            spa_resp = await client.get("/experiments")
            assert spa_resp.status_code == 200
            assert "PRGuard" in spa_resp.text
