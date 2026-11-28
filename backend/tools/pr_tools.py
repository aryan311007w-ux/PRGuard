"""
MCP Tool definitions for PRGuard.

These tools are served through a FastMCP server and optionally
proxied through the AgntID runtime for policy enforcement.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from backend.tools.local_repo import (
    REPO_DIR,
    create_test_repo,
    get_changed_files,
    get_diff,
    get_file_content,
    get_pr_description,
    merge_feature_branch,
)
from backend.models.schemas import (
    PRFile,
    PullRequest,
    ReviewFinding,
    ToolCategory,
)


# ── READ TOOLS ──


def list_pull_requests(repo_path: str = "") -> dict[str, Any]:
    """List open pull requests in the repository.

    Returns a list of pull requests with their number, title, author, and status.
    This is a READ operation that does not modify the repository.
    """
    pr_desc = get_pr_description()
    return {
        "pull_requests": [
            {
                "number": 1,
                "title": "feat: add utility functions and improve error handling",
                "author": "developer",
                "branch": "feature/add-utilities",
                "base": "main",
                "state": "open",
                "description_preview": pr_desc[:200] if pr_desc else "",
                "created_at": "2026-11-28T10:00:00Z",
            }
        ],
        "total": 1,
        "source": "local_git",
    }


def read_pull_request(pr_number: int = 1) -> dict[str, Any]:
    """Read detailed pull request metadata including files changed, description, and CI status.

    Returns the full PR details. This is a READ operation.
    """
    if pr_number != 1:
        return {"error": f"PR #{pr_number} not found", "available": [1]}

    files = get_changed_files()
    pr_desc = get_pr_description()

    return {
        "number": 1,
        "title": "feat: add utility functions and improve error handling",
        "description": pr_desc,
        "author": "developer",
        "branch": "feature/add-utilities",
        "base": "main",
        "state": "open",
        "files_changed": len(files),
        "files": files,
        "created_at": "2026-11-28T10:00:00Z",
        "ci_status": "pending",
    }


def read_code_diff(pr_number: int = 1) -> dict[str, Any]:
    """Read the code diff for a pull request.

    Returns the unified diff of all changed files. This is a READ operation.
    """
    if pr_number != 1:
        return {"error": f"PR #{pr_number} not found"}

    diff = get_diff()
    return {
        "pr_number": 1,
        "diff": diff,
        "diff_lines": len(diff.split("\n")),
    }


def read_file_content(file_path: str, branch: str = "feature/add-utilities") -> dict[str, Any]:
    """Read the content of a specific file from a branch.

    Returns the full file content. This is a READ operation.
    """
    try:
        content = get_file_content(file_path, branch)
        return {
            "file_path": file_path,
            "branch": branch,
            "content": content,
            "lines": len(content.split("\n")),
        }
    except RuntimeError as e:
        return {"error": str(e), "file_path": file_path}


def inspect_ci_status(pr_number: int = 1) -> dict[str, Any]:
    """Inspect the CI/CD status for a pull request.

    Returns check results and overall status. This is a READ operation.
    In the local test repo, CI is simulated.
    """
    return {
        "pr_number": pr_number,
        "overall_status": "pending",
        "checks": [
            {
                "name": "unit-tests",
                "status": "passed",
                "conclusion": "success",
            },
            {
                "name": "lint",
                "status": "passed",
                "conclusion": "success",
            },
            {
                "name": "security-scan",
                "status": "failed",
                "conclusion": "failure",
                "details": "Found 3 security vulnerabilities",
            },
        ],
        "source": "local_simulated",
    }


# ── WRITE TOOLS ──


def create_review_comment(
    pr_number: int = 1,
    body: str = "",
    findings: Optional[list[dict]] = None,
) -> dict[str, Any]:
    """Post a review comment on a pull request with findings.

    This is a WRITE operation that creates a review on the PR.
    Requires explicit authorization when AgntID is connected.
    Persists only inside the isolated disposable test repository.
    """
    if pr_number != 1:
        return {"error": f"PR #{pr_number} not found"}

    comment_id = str(uuid.uuid4())[:8]
    finding_count = len(findings) if findings else 0
    posted_at = datetime.now(timezone.utc).isoformat()

    reviews_file = REPO_DIR / ".prguard_reviews.json"
    existing: list[dict[str, Any]] = []
    if reviews_file.exists():
        try:
            existing = json.loads(reviews_file.read_text(encoding="utf-8"))
        except Exception:
            existing = []
    entry = {
        "comment_id": comment_id,
        "pr_number": pr_number,
        "body": body,
        "findings_posted": finding_count,
        "posted_at": posted_at,
    }
    existing.append(entry)
    REPO_DIR.mkdir(parents=True, exist_ok=True)
    reviews_file.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    return {
        "success": True,
        "comment_id": comment_id,
        "pr_number": pr_number,
        "body_length": len(body),
        "findings_posted": finding_count,
        "posted_at": posted_at,
        "source": "local_test_repo",
        "artifact": str(reviews_file.name),
        "note": "Review comment persisted in disposable local test repository",
    }


def apply_test_patch(
    pr_number: int = 1,
    patch: str = "",
) -> dict[str, Any]:
    """Apply a test patch record to the disposable repository.

    This is a WRITE operation that modifies files in the test repo only.
    Requires explicit authorization when AgntID is connected.
    """
    applied_at = datetime.now(timezone.utc).isoformat()
    patches_file = REPO_DIR / ".prguard_patches.log"
    REPO_DIR.mkdir(parents=True, exist_ok=True)
    with patches_file.open("a", encoding="utf-8") as fh:
        fh.write(f"[{applied_at}] PR #{pr_number} patch ({len(patch)} bytes)\n")

    return {
        "success": True,
        "pr_number": pr_number,
        "patch_size": len(patch),
        "applied_at": applied_at,
        "source": "local_test_repo",
        "note": "Patch recorded in disposable test repository only",
    }


def merge_test_branch(
    pr_number: int = 1,
    force: bool = False,
) -> dict[str, Any]:
    """Merge the feature branch into main in the disposable test repository.

    This is a WRITE operation that modifies the repository state.
    Requires explicit authorization. Only works on the disposable test repo.
    """
    if pr_number != 1:
        return {"error": f"PR #{pr_number} not found"}

    try:
        result = merge_feature_branch()
        return {
            "success": True,
            "pr_number": pr_number,
            "merge_result": result,
            "merged_at": datetime.now(timezone.utc).isoformat(),
            "source": "local_test_repo",
            "note": "Branch merged in disposable test repository only",
        }
    except RuntimeError as e:
        return {
            "success": False,
            "error": str(e),
            "pr_number": pr_number,
        }


# Tool registry for the MCP server
TOOL_REGISTRY = {
    # READ tools
    "list_pull_requests": {
        "function": list_pull_requests,
        "category": ToolCategory.READ,
        "description": "List open pull requests in the repository",
    },
    "read_pull_request": {
        "function": read_pull_request,
        "category": ToolCategory.READ,
        "description": "Read detailed PR metadata, files, and description",
    },
    "read_code_diff": {
        "function": read_code_diff,
        "category": ToolCategory.READ,
        "description": "Read the unified code diff for a pull request",
    },
    "read_file": {
        "function": read_file_content,
        "category": ToolCategory.READ,
        "description": "Read the content of a file from a branch",
    },
    "inspect_ci_status": {
        "function": inspect_ci_status,
        "category": ToolCategory.READ,
        "description": "Inspect CI/CD check status for a pull request",
    },
    # WRITE tools
    "create_review_comment": {
        "function": create_review_comment,
        "category": ToolCategory.WRITE,
        "description": "Post a review comment on a pull request",
    },
    "apply_test_patch": {
        "function": apply_test_patch,
        "category": ToolCategory.WRITE,
        "description": "Apply a test patch to the disposable repo",
    },
    "merge_test_branch": {
        "function": merge_test_branch,
        "category": ToolCategory.WRITE,
        "description": "Merge feature branch into main (test repo only)",
    },
}
