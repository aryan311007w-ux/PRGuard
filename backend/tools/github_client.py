"""
Optional GitHub REST API client (read-only by default).

Used only when both GITHUB_TOKEN and GITHUB_REPO are configured in the
environment. Otherwise PRGuard uses the isolated local test repository.
"""

from __future__ import annotations

import os
from typing import Any, Optional

import httpx


def is_github_configured() -> bool:
    """Return True if GITHUB_TOKEN and GITHUB_REPO are both present."""
    return bool(
        os.environ.get("GITHUB_TOKEN", "").strip()
        and os.environ.get("GITHUB_REPO", "").strip()
    )


class GitHubClient:
    """Minimal server-side GitHub REST API client using httpx."""

    BASE_URL = "https://api.github.com"

    def __init__(self, token: str, repo: str) -> None:
        if "/" not in repo:
            raise ValueError("GITHUB_REPO must be in 'owner/repo' format")
        self._token = token
        self._repo = repo
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "PRGuard-Agent/1.0",
        }

    async def list_pull_requests(self, state: str = "open") -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}/repos/{self._repo}/pulls",
                headers=self._headers,
                params={"state": state, "per_page": 20},
            )
            resp.raise_for_status()
            prs = resp.json()
            return {
                "pull_requests": [
                    {
                        "number": pr["number"],
                        "title": pr["title"],
                        "author": pr["user"]["login"],
                        "branch": pr["head"]["ref"],
                        "base": pr["base"]["ref"],
                        "state": pr["state"],
                        "description_preview": (pr.get("body") or "")[:200],
                        "created_at": pr["created_at"],
                    }
                    for pr in prs
                ],
                "total": len(prs),
                "source": f"github:{self._repo}",
            }

    async def get_pull_request(self, pr_number: int) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=15.0) as client:
            pr_resp = await client.get(
                f"{self.BASE_URL}/repos/{self._repo}/pulls/{pr_number}",
                headers=self._headers,
            )
            pr_resp.raise_for_status()
            pr = pr_resp.json()

            files_resp = await client.get(
                f"{self.BASE_URL}/repos/{self._repo}/pulls/{pr_number}/files",
                headers=self._headers,
            )
            files_resp.raise_for_status()
            files = files_resp.json()

            return {
                "number": pr["number"],
                "title": pr["title"],
                "description": pr.get("body") or "",
                "author": pr["user"]["login"],
                "branch": pr["head"]["ref"],
                "base": pr["base"]["ref"],
                "state": pr["state"],
                "files_changed": len(files),
                "files": [
                    {
                        "filename": f["filename"],
                        "additions": f["additions"],
                        "deletions": f["deletions"],
                        "status": f["status"],
                    }
                    for f in files
                ],
                "created_at": pr["created_at"],
                "ci_status": "unknown",
                "source": f"github:{self._repo}",
            }

    async def get_pull_request_diff(self, pr_number: int) -> dict[str, Any]:
        headers = {**self._headers, "Accept": "application/vnd.github.v3.diff"}
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}/repos/{self._repo}/pulls/{pr_number}",
                headers=headers,
            )
            resp.raise_for_status()
            diff = resp.text
            return {
                "pr_number": pr_number,
                "diff": diff,
                "diff_lines": len(diff.splitlines()),
                "source": f"github:{self._repo}",
            }


def get_github_client() -> Optional[GitHubClient]:
    """Create a GitHubClient if environment credentials are set."""
    if not is_github_configured():
        return None
    return GitHubClient(
        token=os.environ["GITHUB_TOKEN"].strip(),
        repo=os.environ["GITHUB_REPO"].strip(),
    )
