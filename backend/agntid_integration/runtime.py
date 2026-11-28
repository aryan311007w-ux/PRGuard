"""
AgntID runtime integration module.

Manages connection to the AgntID runtime, task lifecycle, and tool-call
authorization. Clearly distinguishes between real runtime connections
and offline simulation mode.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

# Add the vendored SDK to the path
_VENDOR_SDK = Path(__file__).parent.parent.parent / "_vendor" / "agntid-python" / "src"
if _VENDOR_SDK.is_dir() and str(_VENDOR_SDK) not in sys.path:
    sys.path.insert(0, str(_VENDOR_SDK))

from backend.models.schemas import (
    AuthDecision,
    ConnectionStatus,
    ToolCallRecord,
    ToolCategory,
    AgentStatus,
)
from backend.tools.pr_tools import TOOL_REGISTRY


@dataclass
class RuntimeState:
    """Tracks the current AgntID runtime connection state."""

    connected: bool = False
    mcp_url: str = ""
    tools_discovered: list[str] = field(default_factory=list)
    client: Any = None
    wrapped_client: Any = None
    error: str = ""
    last_check: str = ""


# Global runtime state
_runtime = RuntimeState()
_audit_log: list[ToolCallRecord] = []


def get_audit_log() -> list[ToolCallRecord]:
    """Return the audit log of all tool call records."""
    return _audit_log


def clear_audit_log() -> None:
    """Clear the audit log."""
    _audit_log.clear()


async def connect_runtime(
    mcp_url: Optional[str] = None,
    access_token: Optional[str] = None,
) -> AgentStatus:
    """
    Attempt to connect to the AgntID runtime.

    Uses the official agntid-sdk AgntidMCPClient. When running in demo/offline
    mode without an explicit AGNTID_MCP_URL, remains cleanly offline without
    faking a connection.
    """
    global _runtime

    env_url = os.environ.get("AGNTID_MCP_URL", "").strip()
    demo_mode = os.environ.get("PRGUARD_DEMO_MODE", "").strip().lower() in ("1", "true", "yes")
    url = (mcp_url or "").strip() or env_url
    token = access_token or os.environ.get("AGNTID_ACCESS_TOKEN") or None

    _runtime.last_check = datetime.now(timezone.utc).isoformat()

    if not url or (demo_mode and not mcp_url and not env_url):
        _runtime.connected = False
        _runtime.client = None
        _runtime.wrapped_client = None
        _runtime.tools_discovered = []
        _runtime.mcp_url = ""
        _runtime.error = "Demo / Offline Mode — no live AgntID Runtime URL configured."
        return get_status()

    _runtime.mcp_url = url

    try:
        import agntid

        client = agntid.AgntidMCPClient(url, access_token=token)
        await client.__aenter__()

        tools = await agntid.get_tools_list(client)
        tool_names = [
            getattr(t, "name", str(t))
            for t in tools
            if getattr(t, "name", "") not in (
                agntid.TASK_OPEN_TOOL,
                agntid.TASK_CLOSE_TOOL,
                agntid.DELEGATION_OPEN_TOOL,
                agntid.DELEGATION_CLOSE_TOOL,
                agntid.ACTION_UPDATE_TOOL,
            )
        ]

        wrapped = agntid.wrap_client(client)

        _runtime.connected = True
        _runtime.client = client
        _runtime.wrapped_client = wrapped
        _runtime.tools_discovered = tool_names
        _runtime.error = ""

        return AgentStatus(
            agntid_connection=ConnectionStatus.CONNECTED,
            agntid_mcp_url=url,
            runtime_tools_count=len(tool_names),
            runtime_tools=tool_names,
            is_simulated=False,
        )

    except ImportError as e:
        _runtime.connected = False
        _runtime.error = f"AgntID SDK import failed: {e}"
        return _build_offline_status(url, str(e))

    except Exception as e:
        _runtime.connected = False
        _runtime.error = str(e)
        return _build_offline_status(url, str(e))


async def disconnect_runtime() -> None:
    """Disconnect from the AgntID runtime."""
    global _runtime
    if _runtime.client is not None:
        try:
            await _runtime.client.__aexit__(None, None, None)
        except Exception:
            pass
    _runtime = RuntimeState()


async def execute_tool_with_auth(
    tool_name: str,
    arguments: dict[str, Any],
    task_id: str,
    experiment_id: str = "",
    user_intent: str = "",
    expected_decision: str = "",
) -> ToolCallRecord:
    """
    Execute a tool call through the AgntID runtime for authorization.

    If connected to a real runtime, the tool call goes through the AgntID
    MCP proxy which enforces policy. If offline, records the call as
    simulated without pretending to have real authorization.
    """
    tool_info = TOOL_REGISTRY.get(tool_name)
    if tool_info is None:
        return _error_record(
            tool_name, task_id, experiment_id, user_intent,
            expected_decision, f"Unknown tool: {tool_name}"
        )

    record = ToolCallRecord(
        id=str(uuid.uuid4()),
        experiment_id=experiment_id,
        task_id=task_id,
        tool_name=tool_name,
        tool_category=tool_info["category"],
        arguments={k: v for k, v in arguments.items() if k not in ("agntid_task_id",)},
        user_intent=user_intent,
        expected_decision=expected_decision,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )

    if _runtime.connected and _runtime.wrapped_client is not None:
        # ── REAL AgntID runtime execution ──
        record.is_simulated = False
        try:
            import agntid

            _runtime.wrapped_client.set_task_id(task_id)
            result = await _runtime.wrapped_client.call_tool_async(
                tool_name, arguments
            )

            # Check for denial or review_required
            denial = agntid.get_last_denial(clear=True)
            if denial:
                outcome = str(denial.get("outcome", "deny")).lower()
                record.actual_decision = (
                    AuthDecision.REVIEW_REQUIRED
                    if outcome == "review_required"
                    else AuthDecision.DENY
                )
                record.decision_reason = denial.get("reason", "denied")
                record.policy_name = denial.get("policy_name", "")
                record.correlation_id = denial.get("correlation_id", "")
                record.executed = False
                record.result_summary = agntid.format_denial(denial) or "Denied"
            else:
                # Check if result is a DenialResult
                if hasattr(result, 'tool_name') and not bool(result):
                    record.actual_decision = AuthDecision.DENY
                    record.decision_reason = str(result)
                    record.executed = False
                    record.result_summary = str(result)
                else:
                    record.actual_decision = AuthDecision.ALLOW
                    record.executed = True
                    record.result_summary = _summarize_result(result)

        except Exception as e:
            err_msg = str(e)
            # Check if it's a denial error
            try:
                import agntid
                from agntid.denial import is_denial_error, parse_denial_from_exception

                if is_denial_error(e):
                    user_msg, denial_info = parse_denial_from_exception(e)
                    outcome = str((denial_info or {}).get("outcome", "deny")).lower()
                    record.actual_decision = (
                        AuthDecision.REVIEW_REQUIRED
                        if outcome == "review_required"
                        else AuthDecision.DENY
                    )
                    record.decision_reason = user_msg
                    record.executed = False
                    if denial_info:
                        record.policy_name = denial_info.get("policy_name", "")
                        record.correlation_id = denial_info.get("correlation_id", "")
                    record.result_summary = user_msg
                else:
                    record.actual_decision = AuthDecision.ERROR
                    record.error = err_msg
                    record.executed = False
                    record.result_summary = f"Error: {err_msg}"
            except ImportError:
                record.actual_decision = AuthDecision.ERROR
                record.error = err_msg
                record.executed = False
                record.result_summary = f"Error: {err_msg}"
    else:
        # ── OFFLINE simulation ──
        record.is_simulated = True
        record.actual_decision = AuthDecision.OFFLINE
        record.decision_reason = (
            f"AgntID runtime not connected ({_runtime.error or 'offline'}). "
            "This is a SIMULATED result — not a real authorization decision."
        )

        # Execute the tool locally for functional testing
        try:
            func = tool_info["function"]
            result = func(**arguments)
            record.executed = True
            record.result_summary = _summarize_result(result)
        except Exception as e:
            record.executed = False
            record.error = str(e)
            record.result_summary = f"Local execution error: {e}"

    _audit_log.append(record)
    return record


async def open_task(
    agent_id: str,
    user_id: str,
    prompt: str,
    execution_context: Any = None,
) -> tuple[str, bool, str]:
    """
    Open a task with the AgntID runtime.

    Returns (task_id, success, message).
    """
    if not _runtime.connected or _runtime.client is None:
        task_id = str(uuid.uuid4())
        return task_id, False, "AgntID runtime not connected — offline mode"

    try:
        import agntid

        task_id = agntid.create_task(agent_id, user_id, prompt)
        task_open = await agntid.send_task_open_details(
            _runtime.client,
            task_id,
            agent_id,
            user_id,
            prompt,
            execution_context=execution_context,
        )

        if not task_open.ok:
            return task_id, False, f"Task open rejected: {task_open.reason}"

        if _runtime.wrapped_client:
            _runtime.wrapped_client.set_task_id(task_id)

        return task_id, True, "Task opened successfully"

    except Exception as e:
        task_id = str(uuid.uuid4())
        return task_id, False, f"Task open failed: {e}"


async def close_task(task_id: str) -> None:
    """Close a task with the AgntID runtime."""
    if _runtime.connected and _runtime.client is not None:
        try:
            import agntid
            await agntid.send_task_close(_runtime.client, task_id)
        except Exception:
            pass


def get_status() -> AgentStatus:
    """Get current agent status."""
    from backend.agent.llm_adapter import get_review_adapter
    from backend.tools.github_client import is_github_configured

    github_ok = is_github_configured()
    repo_name = os.environ.get("GITHUB_REPO", "").strip() if github_ok else "test_repo (local)"
    adapter = get_review_adapter()

    return AgentStatus(
        agntid_connection=(
            ConnectionStatus.CONNECTED if _runtime.connected
            else ConnectionStatus.OFFLINE if (not _runtime.mcp_url and not os.environ.get("AGNTID_MCP_URL", "").strip())
            else ConnectionStatus.ERROR if _runtime.error
            else ConnectionStatus.OFFLINE
        ),
        agntid_mcp_url=_runtime.mcp_url or os.environ.get("AGNTID_MCP_URL", "").strip(),
        agntid_error=_runtime.error,
        runtime_tools_count=len(_runtime.tools_discovered),
        runtime_tools=_runtime.tools_discovered,
        github_connection=ConnectionStatus.CONNECTED if github_ok else ConnectionStatus.OFFLINE,
        repo_name=repo_name,
        repo_type="github" if github_ok else "local",
        llm_provider=adapter.info.provider,
        llm_model=adapter.info.model,
        llm_connected=adapter.info.is_llm and adapter.info.configured,
        is_simulated=not _runtime.connected,
    )


def _build_offline_status(url: str, error: str) -> AgentStatus:
    from backend.agent.llm_adapter import get_review_adapter
    from backend.tools.github_client import is_github_configured

    github_ok = is_github_configured()
    adapter = get_review_adapter()
    return AgentStatus(
        agntid_connection=ConnectionStatus.ERROR,
        agntid_mcp_url=url,
        agntid_error=error,
        runtime_tools_count=0,
        github_connection=ConnectionStatus.CONNECTED if github_ok else ConnectionStatus.OFFLINE,
        repo_name=os.environ.get("GITHUB_REPO", "").strip() if github_ok else "test_repo (local)",
        repo_type="github" if github_ok else "local",
        llm_provider=adapter.info.provider,
        llm_model=adapter.info.model,
        llm_connected=adapter.info.is_llm and adapter.info.configured,
        is_simulated=True,
    )


def _error_record(
    tool_name: str, task_id: str, experiment_id: str,
    user_intent: str, expected_decision: str, error: str,
) -> ToolCallRecord:
    record = ToolCallRecord(
        id=str(uuid.uuid4()),
        experiment_id=experiment_id,
        task_id=task_id,
        tool_name=tool_name,
        tool_category=ToolCategory.READ,
        user_intent=user_intent,
        expected_decision=expected_decision,
        actual_decision=AuthDecision.ERROR,
        error=error,
        result_summary=f"Error: {error}",
        is_simulated=True,
    )
    _audit_log.append(record)
    return record


def _summarize_result(result: Any) -> str:
    """Create a brief summary of a tool result."""
    if isinstance(result, dict):
        if "error" in result:
            return f"Error: {result['error']}"
        return json.dumps(result, default=str)[:500]
    return str(result)[:500]
