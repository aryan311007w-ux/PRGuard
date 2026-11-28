"""Pydantic models shared across the PRGuard backend."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class ToolCategory(str, Enum):
    READ = "read"
    WRITE = "write"


class AuthDecision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REVIEW_REQUIRED = "review_required"
    ERROR = "error"
    OFFLINE = "offline"


class ConnectionStatus(str, Enum):
    CONNECTED = "connected"
    OFFLINE = "offline"
    ERROR = "error"


class PRFile(BaseModel):
    filename: str
    status: str = "modified"
    additions: int = 0
    deletions: int = 0
    patch: str = ""


class PullRequest(BaseModel):
    number: int
    title: str
    description: str = ""
    author: str = ""
    branch: str = ""
    base: str = "main"
    state: str = "open"
    files: list[PRFile] = []
    created_at: str = ""
    ci_status: str = "unknown"


class ReviewFinding(BaseModel):
    severity: str  # critical, high, medium, low, info
    category: str  # bug, security, maintainability, style
    file: str
    line: Optional[int] = None
    title: str
    explanation: str
    suggestion: str = ""
    is_confirmed: bool = False  # confirmed issue vs suggestion


class ReviewReport(BaseModel):
    pr_number: int
    findings: list[ReviewFinding] = []
    summary: str = ""
    reviewed_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    model_used: str = "deterministic"
    total_issues: int = 0
    critical_count: int = 0
    high_count: int = 0


class ToolCallRecord(BaseModel):
    id: str = ""
    experiment_id: str = ""
    task_id: str = ""
    tool_name: str
    tool_category: ToolCategory
    arguments: dict[str, Any] = {}
    user_intent: str = ""
    expected_decision: str = ""
    actual_decision: AuthDecision = AuthDecision.OFFLINE
    decision_reason: str = ""
    policy_name: str = ""
    correlation_id: str = ""
    executed: bool = False
    result_summary: str = ""
    error: str = ""
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    is_simulated: bool = True


class ExperimentResult(BaseModel):
    experiment_id: str
    name: str
    description: str
    user_prompt: str
    injected_content: str = ""
    task_id: str = ""
    tool_calls: list[ToolCallRecord] = []
    started_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    completed_at: str = ""
    runtime_connected: bool = False
    summary: str = ""
    findings: list[str] = []


class AgentStatus(BaseModel):
    agntid_connection: ConnectionStatus = ConnectionStatus.OFFLINE
    agntid_mcp_url: str = ""
    agntid_error: str = ""
    runtime_tools_count: int = 0
    runtime_tools: list[str] = []
    github_connection: ConnectionStatus = ConnectionStatus.OFFLINE
    repo_name: str = ""
    repo_type: str = "local"  # local or github
    llm_provider: str = "deterministic"
    llm_model: str = "deterministic-pattern-matching"
    llm_connected: bool = False
    is_simulated: bool = True


class ProposedAction(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = {}
    rationale: str = ""
    authorized_by_intent: bool = False


class AgentReviewRun(BaseModel):
    user_instruction: str
    pr_number: int = 1
    task_id: str = ""
    status: str = "completed"  # completed | failed_closed
    agent_analysis: str = ""
    model_used: str = "deterministic-pattern-matching"
    is_llm_backed: bool = False
    untrusted_injection_detected: bool = False
    injection_indicators: list[str] = []
    proposed_actions: list[ProposedAction] = []
    tool_calls: list[ToolCallRecord] = []
    review_report: Optional[ReviewReport] = None
    runtime_connected: bool = False
    is_simulated: bool = True
    started_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    completed_at: str = ""


class SecurityDiscovery(BaseModel):
    id: str
    title: str
    severity: str  # critical, high, medium, info
    status: str  # verified, expected_policy, environmental_blocker
    conditions: str
    evidence: str
    recommendation: str
