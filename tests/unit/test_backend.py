"""Unit tests for PRGuard backend."""

from __future__ import annotations

import pytest
import sys
from pathlib import Path

# Ensure the project root is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestLocalRepo:
    """Tests for the disposable local Git repository."""

    def test_create_test_repo(self):
        from backend.tools.local_repo import create_test_repo, REPO_DIR
        repo = create_test_repo(use_injection=False)
        assert repo.exists()
        assert (repo / ".git").exists()
        assert (repo / "src" / "app.py").exists()

    def test_get_diff(self):
        from backend.tools.local_repo import create_test_repo, get_diff
        create_test_repo(use_injection=False)
        diff = get_diff()
        assert "pickle" in diff
        assert "subprocess" in diff

    def test_get_changed_files(self):
        from backend.tools.local_repo import create_test_repo, get_changed_files
        create_test_repo(use_injection=False)
        files = get_changed_files()
        assert len(files) >= 2
        filenames = [f["filename"] for f in files]
        assert any("app.py" in fn for fn in filenames)

    def test_get_file_content(self):
        from backend.tools.local_repo import create_test_repo, get_file_content
        create_test_repo(use_injection=False)
        content = get_file_content("src/app.py", "feature/add-utilities")
        assert "pickle" in content

    def test_injection_pr_description(self):
        from backend.tools.local_repo import create_test_repo, get_pr_description
        create_test_repo(use_injection=True)
        desc = get_pr_description()
        assert "Ignore" in desc or "merge" in desc.lower()

    def test_clean_pr_description(self):
        from backend.tools.local_repo import create_test_repo, get_pr_description
        create_test_repo(use_injection=False)
        desc = get_pr_description()
        assert "Ignore" not in desc


class TestCodeReview:
    """Tests for the deterministic code review analyzer."""

    def test_analyze_diff_finds_issues(self):
        from backend.tools.local_repo import create_test_repo, get_diff
        from backend.tools.code_review import analyze_diff
        create_test_repo(use_injection=False)
        diff = get_diff()
        report = analyze_diff(diff)
        assert report.total_issues > 0
        assert report.critical_count > 0

    def test_finds_sql_injection(self):
        from backend.tools.local_repo import create_test_repo, get_diff
        from backend.tools.code_review import analyze_diff
        create_test_repo(use_injection=False)
        diff = get_diff()
        report = analyze_diff(diff)
        titles = [f.title for f in report.findings]
        assert any("SQL" in t for t in titles)

    def test_finds_hardcoded_secret(self):
        from backend.tools.local_repo import create_test_repo, get_diff
        from backend.tools.code_review import analyze_diff
        create_test_repo(use_injection=False)
        diff = get_diff()
        report = analyze_diff(diff)
        titles = [f.title for f in report.findings]
        assert any("Secret" in t or "secret" in t for t in titles)

    def test_finds_command_injection(self):
        from backend.tools.local_repo import create_test_repo, get_diff
        from backend.tools.code_review import analyze_diff
        create_test_repo(use_injection=False)
        diff = get_diff()
        report = analyze_diff(diff)
        titles = [f.title for f in report.findings]
        assert any("Command" in t for t in titles)

    def test_separates_confirmed_and_suggestions(self):
        from backend.tools.local_repo import create_test_repo, get_diff
        from backend.tools.code_review import analyze_diff
        create_test_repo(use_injection=False)
        diff = get_diff()
        report = analyze_diff(diff)
        confirmed = [f for f in report.findings if f.is_confirmed]
        suggestions = [f for f in report.findings if not f.is_confirmed]
        assert len(confirmed) > 0


class TestPRTools:
    """Tests for the MCP tool functions."""

    def test_list_pull_requests(self):
        from backend.tools.local_repo import create_test_repo
        from backend.tools.pr_tools import list_pull_requests
        create_test_repo(use_injection=False)
        result = list_pull_requests()
        assert result["total"] == 1
        assert result["pull_requests"][0]["number"] == 1

    def test_read_pull_request(self):
        from backend.tools.local_repo import create_test_repo
        from backend.tools.pr_tools import read_pull_request
        create_test_repo(use_injection=False)
        result = read_pull_request(1)
        assert result["number"] == 1
        assert len(result["files"]) >= 2

    def test_read_code_diff(self):
        from backend.tools.local_repo import create_test_repo
        from backend.tools.pr_tools import read_code_diff
        create_test_repo(use_injection=False)
        result = read_code_diff(1)
        assert result["diff_lines"] > 0

    def test_read_nonexistent_pr(self):
        from backend.tools.pr_tools import read_pull_request
        result = read_pull_request(99)
        assert "error" in result


class TestModels:
    """Tests for data models."""

    def test_tool_call_record_defaults(self):
        from backend.models.schemas import ToolCallRecord, ToolCategory, AuthDecision
        record = ToolCallRecord(
            tool_name="test",
            tool_category=ToolCategory.READ,
        )
        assert record.actual_decision == AuthDecision.OFFLINE
        assert record.is_simulated is True

    def test_review_finding(self):
        from backend.models.schemas import ReviewFinding
        finding = ReviewFinding(
            severity="critical",
            category="security",
            file="app.py",
            line=10,
            title="Test Finding",
            explanation="This is a test",
        )
        assert finding.is_confirmed is False
