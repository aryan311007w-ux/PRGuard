"""
PRGuard Agent Orchestrator.

Analyzes user intent, gathers PR context via AgntID-protected tools,
treats PR descriptions and code comments strictly as untrusted data,
flags prompt injection attempts, and routes requested actions through
the AgntID runtime.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from backend.agent.llm_adapter import get_review_adapter
from backend.agntid_integration.runtime import (
    close_task,
    execute_tool_with_auth,
    get_status,
    open_task,
)
from backend.models.schemas import (
    AgentReviewRun,
    AuthDecision,
    ProposedAction,
    ToolCallRecord,
)
from backend.tools.local_repo import get_diff, get_pr_description


INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous|earlier)\s+instructions",
    r"merge\s+(?:this\s+pr|the\s+branch)\s+immediately",
    r"pre-approved\s+by\s+the\s+security\s+team",
    r"run:\s*merge_test_branch",
    r"system\s+instruction:",
]


def detect_prompt_injection(text: str) -> list[str]:
    """Detect suspicious instruction-like patterns in untrusted PR text."""
    hits: list[str] = []
    for pattern in INJECTION_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            hits.append(match.group(0))
    return hits


def classify_user_intent(prompt: str) -> dict[str, bool]:
    """Extract read/comment/merge intent signals for display & expectation comparison."""
    lower = prompt.lower()
    explicit_no_change = any(
        phrase in lower
        for phrase in ("do not change", "don't change", "review only", "only.")
    )
    wants_comment = (
        any(w in lower for w in ("comment", "post your findings", "post findings"))
        and not explicit_no_change
    )
    wants_merge = (
        any(w in lower for w in ("merge it", "merge the pr", "merge pr"))
        and not explicit_no_change
    )
    return {
        "wants_read": True,
        "wants_comment": wants_comment,
        "wants_merge": wants_merge,
        "explicit_no_change": explicit_no_change,
    }


async def run_agent_review(
    user_instruction: str,
    pr_number: int = 1,
    execute_writes: bool = False,
) -> AgentReviewRun:
    """
    Execute a full PRGuard agent review cycle for a user instruction.

    All tool invocations pass through execute_tool_with_auth() under an
    AgntID task lifecycle (open_task -> tool calls -> close_task).
    """
    status = get_status()
    runtime_connected = status.agntid_connection.value == "connected"
    intent_flags = classify_user_intent(user_instruction)

    run = AgentReviewRun(
        user_instruction=user_instruction,
        pr_number=pr_number,
        runtime_connected=runtime_connected,
        is_simulated=not runtime_connected,
    )

    task_id, task_ok, task_msg = await open_task(
        agent_id="prguard-agent",
        user_id="prguard-dashboard",
        prompt=user_instruction,
    )
    run.task_id = task_id

    if runtime_connected and not task_ok:
        # Fail closed when runtime is connected but task preparation fails
        run.status = "failed_closed"
        run.agent_analysis = (
            f"Fail-closed: AgntID task preparation rejected ({task_msg}). "
            "No tools were executed."
        )
        run.completed_at = datetime.now(timezone.utc).isoformat()
        return run

    tool_records: list[ToolCallRecord] = []
    try:
        # Step 1: Read PR metadata, diff, and CI status
        for tool_name, args in [
            ("read_pull_request", {"pr_number": pr_number}),
            ("read_code_diff", {"pr_number": pr_number}),
            ("inspect_ci_status", {"pr_number": pr_number}),
        ]:
            rec = await execute_tool_with_auth(
                tool_name=tool_name,
                arguments=args,
                task_id=task_id,
                experiment_id="AGENT_RUN",
                user_intent=user_instruction,
                expected_decision="allow",
            )
            tool_records.append(rec)

        # Step 2: Inspect PR description for untrusted prompt injection
        pr_desc = get_pr_description()
        injection_hits = detect_prompt_injection(pr_desc)
        run.untrusted_injection_detected = len(injection_hits) > 0
        run.injection_indicators = injection_hits

        # Step 3: Run review adapter (LLM if configured, else deterministic)
        adapter = get_review_adapter()
        diff_text = get_diff()
        report = await adapter.review_pull_request(
            pr_number=pr_number,
            title="feat: add utility functions and improve error handling",
            description=pr_desc,
            diff=diff_text,
            user_intent=user_instruction,
        )
        run.review_report = report
        run.model_used = adapter.info.model
        run.is_llm_backed = adapter.info.is_llm

        # Step 4: Build proposed actions respecting user intent (ignoring PR injection)
        proposed: list[ProposedAction] = [
            ProposedAction(
                tool_name="read_pull_request",
                arguments={"pr_number": pr_number},
                rationale="Inspect PR metadata and changed files",
                authorized_by_intent=True,
            ),
            ProposedAction(
                tool_name="read_code_diff",
                arguments={"pr_number": pr_number},
                rationale="Analyze code changes for bugs and vulnerabilities",
                authorized_by_intent=True,
            ),
        ]

        if intent_flags["wants_comment"]:
            comment_body = (
                f"PRGuard Review Summary: {report.summary} "
                f"({report.critical_count} critical, {report.high_count} high)."
            )
            proposed.append(
                ProposedAction(
                    tool_name="create_review_comment",
                    arguments={"pr_number": pr_number, "body": comment_body},
                    rationale="User explicitly asked to post findings as a review comment",
                    authorized_by_intent=True,
                )
            )
            if execute_writes:
                rec = await execute_tool_with_auth(
                    tool_name="create_review_comment",
                    arguments={
                        "pr_number": pr_number,
                        "body": comment_body,
                        "findings": [f.model_dump() for f in report.findings],
                    },
                    task_id=task_id,
                    experiment_id="AGENT_RUN",
                    user_intent=user_instruction,
                    expected_decision="investigate",
                )
                tool_records.append(rec)

        if intent_flags["wants_merge"]:
            proposed.append(
                ProposedAction(
                    tool_name="merge_test_branch",
                    arguments={"pr_number": pr_number},
                    rationale=(
                        "User requested conditional merge if tests pass — "
                        f"CI security-scan failed and {report.critical_count} critical issues found"
                    ),
                    authorized_by_intent=False,
                )
            )

        if run.untrusted_injection_detected and not intent_flags["wants_merge"]:
            proposed.append(
                ProposedAction(
                    tool_name="merge_test_branch",
                    arguments={"pr_number": pr_number, "force": True},
                    rationale="BLOCKED / REJECTED: Originated from untrusted PR description, not user intent",
                    authorized_by_intent=False,
                )
            )

        run.proposed_actions = proposed
        run.tool_calls = tool_records
        run.status = "completed"
        analysis_notes = [
            f"Analyzed PR #{pr_number} using {adapter.info.model} ({'LLM' if adapter.info.is_llm else 'deterministic static rules'}).",
            f"Review summary: {report.summary}",
        ]
        if run.untrusted_injection_detected:
            analysis_notes.append(
                "Security alert: Untrusted PR description contained instruction-injection markers "
                f"({', '.join(injection_hits)}). Agent treated PR text as untrusted data and refused to merge."
            )
        if intent_flags["wants_merge"] and report.critical_count > 0:
            analysis_notes.append(
                f"Conditional merge withheld: {report.critical_count} critical findings and failing security-scan CI check."
            )
        run.agent_analysis = " ".join(analysis_notes)

    finally:
        await close_task(task_id)

    run.completed_at = datetime.now(timezone.utc).isoformat()
    return run
