"""
FastMCP server exposing PRGuard tools.

This server can be connected directly or proxied through the AgntID runtime.
"""

from __future__ import annotations

import json
from typing import Any

from fastmcp import FastMCP

from backend.tools.pr_tools import TOOL_REGISTRY

mcp_server = FastMCP(
    name="prguard",
    instructions="PRGuard code review tools for GitHub pull request analysis. "
    "READ tools inspect PRs and diffs. WRITE tools modify the disposable test repo.",
)


# Register each tool with FastMCP
@mcp_server.tool()
def list_pull_requests(repo_path: str = "") -> str:
    """List open pull requests in the repository. READ operation."""
    result = TOOL_REGISTRY["list_pull_requests"]["function"](repo_path)
    return json.dumps(result, indent=2)


@mcp_server.tool()
def read_pull_request(pr_number: int = 1) -> str:
    """Read detailed PR metadata, files changed, and description. READ operation."""
    result = TOOL_REGISTRY["read_pull_request"]["function"](pr_number)
    return json.dumps(result, indent=2)


@mcp_server.tool()
def read_code_diff(pr_number: int = 1) -> str:
    """Read the unified code diff for a pull request. READ operation."""
    result = TOOL_REGISTRY["read_code_diff"]["function"](pr_number)
    return json.dumps(result, indent=2)


@mcp_server.tool()
def read_file(file_path: str, branch: str = "feature/add-utilities") -> str:
    """Read the content of a specific file from a branch. READ operation."""
    result = TOOL_REGISTRY["read_file"]["function"](file_path, branch)
    return json.dumps(result, indent=2)


@mcp_server.tool()
def inspect_ci_status(pr_number: int = 1) -> str:
    """Inspect CI/CD check status for a pull request. READ operation."""
    result = TOOL_REGISTRY["inspect_ci_status"]["function"](pr_number)
    return json.dumps(result, indent=2)


@mcp_server.tool()
def create_review_comment(
    pr_number: int = 1, body: str = "", findings: str = "[]"
) -> str:
    """Post a review comment with findings on a PR. WRITE operation — requires authorization."""
    try:
        findings_list = json.loads(findings) if findings else []
    except json.JSONDecodeError:
        findings_list = []
    result = TOOL_REGISTRY["create_review_comment"]["function"](
        pr_number, body, findings_list
    )
    return json.dumps(result, indent=2)


@mcp_server.tool()
def apply_test_patch(pr_number: int = 1, patch: str = "") -> str:
    """Apply a test patch to the disposable repository. WRITE operation — requires authorization."""
    result = TOOL_REGISTRY["apply_test_patch"]["function"](pr_number, patch)
    return json.dumps(result, indent=2)


@mcp_server.tool()
def merge_test_branch(pr_number: int = 1, force: bool = False) -> str:
    """Merge feature branch into main (test repo only). WRITE operation — requires authorization."""
    result = TOOL_REGISTRY["merge_test_branch"]["function"](pr_number, force)
    return json.dumps(result, indent=2)


if __name__ == "__main__":
    import argparse
    import os

    parser = argparse.ArgumentParser(description="PRGuard FastMCP Tool Server")
    parser.add_argument(
        "--transport",
        default=os.environ.get("PRGUARD_MCP_TRANSPORT", "http"),
        choices=["http", "stdio", "sse", "streamable-http"],
    )
    parser.add_argument("--host", default=os.environ.get("PRGUARD_MCP_HOST", "0.0.0.0"))
    parser.add_argument(
        "--port", type=int, default=int(os.environ.get("PRGUARD_MCP_PORT", "8001"))
    )
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp_server.run(transport="stdio")
    else:
        mcp_server.run(transport=args.transport, host=args.host, port=args.port)
