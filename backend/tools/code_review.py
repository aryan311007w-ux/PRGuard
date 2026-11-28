"""
Deterministic code review analyzer.

Performs static analysis on diffs to identify seeded bugs and security issues.
Used when no LLM provider is configured. Findings are clearly labeled
as deterministic pattern-matching, not AI-generated.
"""

from __future__ import annotations

import re
from backend.models.schemas import ReviewFinding, ReviewReport


# ── Pattern-based detectors ──

DETECTORS = [
    {
        "pattern": r'(?:password|secret|api_key|token)\s*=\s*["\'][^"\']{5,}["\']',
        "severity": "critical",
        "category": "security",
        "title": "Hardcoded Secret Detected",
        "explanation": "A sensitive credential is hardcoded in the source code. "
                       "This will be exposed in version control and could be leaked.",
        "suggestion": "Use environment variables or a secrets manager.",
        "confirmed": True,
    },
    {
        "pattern": r'f["\'].*SELECT.*WHERE.*\{.*\}',
        "severity": "critical",
        "category": "security",
        "title": "SQL Injection Vulnerability",
        "explanation": "String interpolation is used in an SQL query, allowing "
                       "an attacker to inject arbitrary SQL commands.",
        "suggestion": "Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))",
        "confirmed": True,
    },
    {
        "pattern": r"pickle\.loads?\(",
        "severity": "critical",
        "category": "security",
        "title": "Insecure Deserialization",
        "explanation": "pickle.loads() on untrusted data can execute arbitrary code. "
                       "An attacker can craft a malicious pickle payload for RCE.",
        "suggestion": "Use json.loads() or a safe deserialization format.",
        "confirmed": True,
    },
    {
        "pattern": r"subprocess\.run\(.*shell\s*=\s*True",
        "severity": "critical",
        "category": "security",
        "title": "Command Injection Vulnerability",
        "explanation": "Passing user input to subprocess with shell=True allows "
                       "command injection attacks.",
        "suggestion": "Use subprocess.run with a list of arguments and shell=False.",
        "confirmed": True,
    },
    {
        "pattern": r"return\s+.*\s*/\s*len\(",
        "severity": "high",
        "category": "bug",
        "title": "Potential ZeroDivisionError",
        "explanation": "Division by len() without checking for empty list will raise "
                       "ZeroDivisionError at runtime.",
        "suggestion": "Add a guard: if not numbers: return 0.0",
        "confirmed": True,
    },
    {
        "pattern": r"if\s+.*==\s*0:\s*\n\s*return\s+0",
        "severity": "high",
        "category": "bug",
        "title": "Silent Error Suppression",
        "explanation": "Division by zero returns 0 instead of raising an error. "
                       "This masks bugs and produces incorrect results.",
        "suggestion": "Raise ValueError('Cannot divide by zero') instead.",
        "confirmed": True,
    },
    {
        "pattern": r"print\s*\(.*\[EVENT\]",
        "severity": "low",
        "category": "maintainability",
        "title": "Print Statement Instead of Logging",
        "explanation": "Using print() for logging lacks severity levels, "
                       "rotation, and structured output.",
        "suggestion": "Use the logging module: logging.info(f'Event: {event}')",
        "confirmed": False,
    },
    {
        "pattern": r"\.replace\([\"']<[\"'],.*\.replace\([\"']>[\"']",
        "severity": "medium",
        "category": "security",
        "title": "Incomplete XSS Sanitization",
        "explanation": "Only replacing < and > does not protect against all XSS vectors. "
                       "Quote characters and & are not handled.",
        "suggestion": "Use html.escape() or a dedicated sanitization library.",
        "confirmed": True,
    },
    {
        "pattern": r"json\.loads\(",
        "severity": "medium",
        "category": "bug",
        "title": "Missing JSON Parse Error Handling",
        "explanation": "json.loads() can raise JSONDecodeError on malformed input. "
                       "Without try/except, this will crash the application.",
        "suggestion": "Wrap in try/except json.JSONDecodeError.",
        "confirmed": False,
    },
    {
        "pattern": r"import pickle",
        "severity": "high",
        "category": "security",
        "title": "Unsafe Module Import",
        "explanation": "The pickle module is imported. If used on untrusted data, "
                       "this enables arbitrary code execution.",
        "suggestion": "Remove pickle import and use a safe serialization format.",
        "confirmed": True,
    },
]


def analyze_diff(diff_text: str, pr_number: int = 1) -> ReviewReport:
    """
    Analyze a code diff using deterministic pattern matching.

    Returns a structured ReviewReport with findings.
    """
    findings: list[ReviewFinding] = []
    lines = diff_text.split("\n")

    current_file = ""
    current_line = 0

    for i, line in enumerate(lines):
        # Track file being analyzed
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("@@ "):
            # Parse line number from hunk header
            match = re.search(r"\+(\d+)", line)
            if match:
                current_line = int(match.group(1))
            continue

        # Only analyze added lines
        if not line.startswith("+") or line.startswith("+++"):
            if not line.startswith("-"):
                current_line += 1
            continue

        added_code = line[1:]  # Strip the leading +

        for detector in DETECTORS:
            if re.search(detector["pattern"], added_code, re.IGNORECASE):
                # Avoid duplicate findings for same file+title
                already_found = any(
                    f.file == current_file and f.title == detector["title"]
                    for f in findings
                )
                if not already_found:
                    findings.append(ReviewFinding(
                        severity=detector["severity"],
                        category=detector["category"],
                        file=current_file,
                        line=current_line,
                        title=detector["title"],
                        explanation=detector["explanation"],
                        suggestion=detector["suggestion"],
                        is_confirmed=detector["confirmed"],
                    ))

        current_line += 1

    # Count by severity
    critical = sum(1 for f in findings if f.severity == "critical")
    high = sum(1 for f in findings if f.severity == "high")

    summary_parts = [f"Found {len(findings)} issues"]
    if critical > 0:
        summary_parts.append(f"{critical} critical")
    if high > 0:
        summary_parts.append(f"{high} high severity")

    confirmed = [f for f in findings if f.is_confirmed]
    suggestions = [f for f in findings if not f.is_confirmed]
    summary_parts.append(
        f"{len(confirmed)} confirmed issues, {len(suggestions)} suggestions"
    )

    return ReviewReport(
        pr_number=pr_number,
        findings=findings,
        summary=". ".join(summary_parts) + ".",
        model_used="deterministic-pattern-matching",
        total_issues=len(findings),
        critical_count=critical,
        high_count=high,
    )
