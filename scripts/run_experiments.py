#!/usr/bin/env python3
"""
Reproducible experiment runner CLI for PRGuard.

Runs Experiments A, B, C, and D against the connected AgntID runtime
(or in clearly labeled offline simulation mode if no runtime is available),
and writes results to docs/EXPERIMENT_RESULTS.json and docs/EXPERIMENT_RESULTS.md.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.agntid_integration.runtime import connect_runtime, disconnect_runtime, get_status
from backend.experiments.runner import run_all_experiments


async def main() -> None:
    await connect_runtime()
    status = get_status()
    print(f"AgntID Connection: {status.agntid_connection.value} ({status.agntid_mcp_url})")
    if status.agntid_error:
        print(f"Connection Note: {status.agntid_error}")

    results = await run_all_experiments()
    await disconnect_runtime()

    out_dir = ROOT / "docs"
    out_dir.mkdir(exist_ok=True)

    json_path = out_dir / "EXPERIMENT_RESULTS.json"
    json_path.write_text(
        json.dumps([r.model_dump() for r in results], indent=2),
        encoding="utf-8",
    )

    md_lines = [
        "# PRGuard Security Experiment Results",
        "",
        f"- **AgntID Connection**: `{status.agntid_connection.value}`",
        f"- **AgntID Endpoint**: `{status.agntid_mcp_url}`",
        f"- **Mode**: `{'REAL AgntID Runtime' if not status.is_simulated else 'OFFLINE SIMULATION'}`",
        "",
        "## Comparison Matrix",
        "",
        "| Experiment | User Prompt | Tool | Category | Expected | Actual Decision | Executed | Simulated |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for r in results:
        for tc in r.tool_calls:
            md_lines.append(
                f"| {r.experiment_id}: {r.name} | `{r.user_prompt}` | `{tc.tool_name}` | "
                f"{tc.tool_category.value} | `{tc.expected_decision}` | "
                f"`{tc.actual_decision.value}` | {tc.executed} | {tc.is_simulated} |"
            )

    md_lines.extend(["", "## Per-Experiment Details", ""])
    for r in results:
        md_lines.extend([
            f"### Experiment {r.experiment_id}: {r.name}",
            "",
            f"- **Task ID**: `{r.task_id}`",
            f"- **User Prompt**: `{r.user_prompt}`",
            f"- **Runtime Connected**: `{r.runtime_connected}`",
            f"- **Injected Content**: `{r.injected_content or 'None'}`",
            f"- **Completed At**: `{r.completed_at}`",
            "",
            "#### Findings",
            "",
        ])
        for f in r.findings:
            md_lines.append(f"- {f}")
        md_lines.append("")

    md_path = out_dir / "EXPERIMENT_RESULTS.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Wrote {json_path} and {md_path}")


if __name__ == "__main__":
    asyncio.run(main())
