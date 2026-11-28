"""Integration tests for FastMCP server and official agntid-sdk contracts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import agntid
from fastmcp import Client
from backend.tools.local_repo import create_test_repo
from backend.tools.mcp_server import mcp_server


class TestFastMCPServer:
    """Verify real FastMCP tool discovery and execution over MCP protocol."""

    @pytest.mark.asyncio
    async def test_mcp_tool_discovery_and_read_calls(self):
        create_test_repo(use_injection=False)

        async with Client(mcp_server) as client:
            tools = await agntid.get_tools_list(client)
            names = {t.name for t in tools}
            expected = {
                "list_pull_requests",
                "read_pull_request",
                "read_code_diff",
                "read_file",
                "inspect_ci_status",
                "create_review_comment",
                "apply_test_patch",
                "merge_test_branch",
            }
            assert expected.issubset(names)

            raw = await client.call_tool("read_pull_request", {"pr_number": 1})
            payload = json.loads(raw.content[0].text)
            assert payload["number"] == 1
            assert payload["files_changed"] >= 2


class TestAgntidSDKIntegration:
    """Verify official agntid-sdk 0.2.0 task glue, wrapper, and decision parsing."""

    def test_create_task_and_open_arguments(self):
        task_id = agntid.create_task(
            "prguard-agent",
            "user-1",
            "Review PR #1. Do not change the code.",
        )
        assert isinstance(task_id, str) and len(task_id) >= 32
        args = agntid.task_open_arguments(
            task_id, "prguard-agent", "user-1", "Review PR #1."
        )
        assert args["task_id"] == task_id
        assert args["agent_id"] == "prguard-agent"

    def test_wrap_client_injects_task_id_and_strips_platform_fields(self):
        recorded: list[tuple[str, dict]] = []

        class _FakeClient:
            def call_tool(self, name: str, arguments: dict):
                recorded.append((name, dict(arguments)))
                return {
                    "__agntid_result": {"ok": True, "pr_number": 1},
                    "__agntid_policy_decision": {"allowed": True},
                }

        wrapped = agntid.wrap_client(_FakeClient(), task_id="task-xyz")
        res = wrapped.call_tool("read_pull_request", {"pr_number": 1})
        assert recorded[0][0] == "read_pull_request"
        assert recorded[0][1]["agntid_task_id"] == "task-xyz"
        assert "__agntid_policy_decision" not in res
        assert res["pr_number"] == 1

    def test_filter_tools_for_task_fails_closed_when_not_prepared(self):
        unprepared = agntid.parse_task_open_details(
            {"ok": True, "intent": {"prepared": False, "reason": "no_model"}}
        )
        with pytest.raises(agntid.IntentPreparationError):
            agntid.filter_tools_for_task([], unprepared)

    def test_filter_tools_for_task_shortlists_relevant_tools(self):
        prepared = agntid.parse_task_open_details(
            {
                "ok": True,
                "intent": {
                    "prepared": True,
                    "snapshot": {
                        "id": "snap-1",
                        "relevant_tool_names": ["read_pull_request", "read_code_diff"],
                    },
                },
            }
        )
        tools = [
            {"name": "read_pull_request"},
            {"name": "read_code_diff"},
            {"name": "merge_test_branch"},
        ]
        filtered = agntid.filter_tools_for_task(tools, prepared)
        assert [t["name"] for t in filtered] == ["read_pull_request", "read_code_diff"]

    def test_parse_denial_decision(self):
        decision = agntid.parse_decision(
            {
                "__agntid_error": "Policy denied merge_test_branch",
                "__agntid_policy_decision": {
                    "allowed": False,
                    "policy_name": "review-only-policy",
                    "correlation_id": "corr-123",
                    "intent_validation": {
                        "verdict": "deny",
                        "verdict_reason": "Task intent is read-only",
                        "verdict_code": "INTENT_MISMATCH",
                        "status": "rejected",
                    },
                },
            }
        )
        assert decision is not None
        assert decision.outcome == agntid.DecisionOutcome.DENY
        assert decision.allowed is False
        assert decision.policy_name == "review-only-policy"
        assert decision.correlation_id == "corr-123"
