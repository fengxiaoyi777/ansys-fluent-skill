#!/usr/bin/env python3
"""Assemble a clean Markdown CFD verification report from skill JSON/PNG outputs."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _load_json(path: Path | None) -> dict[str, Any] | None:
    if path and path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def build_markdown_report(
    title: str,
    mesh_plan: dict[str, Any] | None = None,
    mesh_check: dict[str, Any] | None = None,
    case_audit: dict[str, Any] | None = None,
    qa_report: dict[str, Any] | None = None,
    gci_report: dict[str, Any] | None = None,
    figures: list[Path] | None = None,
    notes: list[str] | None = None,
) -> str:
    gate_statuses: list[tuple[str, str]] = []
    if mesh_check:
        ok = mesh_check.get("gate", {}).get("passed", False)
        gate_statuses.append(("Mesh Import Gate", "PASS" if ok else "FAIL"))
    if case_audit:
        st = case_audit.get("overall_status", "UNKNOWN")
        gate_statuses.append(("Case Static Audit", st))
    if qa_report and "transcript_qa" in qa_report:
        fatal = qa_report["transcript_qa"].get("has_fatal_error", False)
        gate_statuses.append(("Solver Transcript QA", "FAIL" if fatal else "PASS"))
    if gci_report:
        ok = gci_report.get("passed", False)
        gate_statuses.append(("ASME GCI Mesh Independence", "PASS" if ok else "FAIL"))

    any_fail = any(s in {"FAIL", "RED"} for _, s in gate_statuses)
    overall = "FAIL (Action Required)" if any_fail else ("PASS" if gate_statuses else "INCOMPLETE")

    lines: list[str] = [
        f"# {title}",
        "",
        f"- **Generated (UTC)**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Overall Verification Verdict**: **{overall}**",
        "",
        "## 1. Executive Gate Summary",
        "",
        "| Gate | Status |",
        "| :--- | :--- |",
    ]
    if gate_statuses:
        for name, st in gate_statuses:
            lines.append(f"| {name} | **{st}** |")
    else:
        lines.append("| (No gate JSON inputs provided) | N/A |")

    if mesh_plan:
        d = mesh_plan.get("derived", {})
        lines.extend(
            [
                "",
                "## 2. Boundary-Layer & Mesh Plan",
                "",
                f"- **Reynolds Number**: `{d.get('reynolds_number')}`",
                f"- **First-Layer Height (`y1`)**: `{d.get('first_layer_height_mm')} mm` (`{d.get('first_layer_height_m')} m`)",
                f"- **Recommended Prism Layers**: `{d.get('recommended_prism_layers')}`",
                f"- **Skin Friction Correlation**: {mesh_plan.get('formulas', {}).get('skin_friction', 'N/A')}",
            ]
        )
        if mesh_plan.get("assumptions"):
            lines.append("- **Explicit Assumptions**: " + "; ".join(mesh_plan["assumptions"]))

    if mesh_check:
        m = mesh_check.get("metrics", {})
        g = mesh_check.get("gate", {})
        lines.extend(
            [
                "",
                "## 3. Fluent Mesh Import & Quality Gate",
                "",
                f"- **Cell Count**: `{m.get('cell_count')}`",
                f"- **Min Orthogonal Quality**: `{m.get('min_orthogonal_quality')}`",
                f"- **Max Skewness**: `{m.get('max_skewness')}`",
                f"- **Max Aspect Ratio**: `{m.get('max_aspect_ratio')}`",
                f"- **Gate Passed**: `{g.get('passed')}`",
            ]
        )
        if g.get("failure_reasons"):
            lines.append("- **Failure Reasons**: " + "; ".join(g["failure_reasons"]))

    if case_audit:
        lines.extend(
            [
                "",
                "## 4. Case Static Audit",
                "",
                f"- **Overall**: `{case_audit.get('overall_status')}` ({case_audit.get('counts')})",
            ]
        )
        for item in case_audit.get("findings", []):
            if item["level"] != "GREEN":
                lines.append(f"- **[{item['level']}] {item['code']}**: {item['message']} -> {item['recommendation']}")

    if gci_report:
        r = gci_report.get("results", {})
        lines.extend(
            [
                "",
                "## 5. ASME GCI Mesh-Independence Study",
                "",
                f"- **Convergence Type**: `{r.get('convergence_type')}`",
                f"- **Apparent Order `p`**: `{r.get('apparent_order_p')}`",
                f"- **Fine-Grid GCI (`GCI_21`)**: `{r.get('gci_fine_21_pct')}%`",
                f"- **Extrapolated Value**: `{r.get('extrapolated_phi_21')}`",
                f"- **Passed**: `{gci_report.get('passed')}`",
            ]
        )

    if figures:
        lines.extend(["", "## 6. Diagnostic Figures", ""])
        for fig in figures:
            lines.append(f"![{fig.stem}]({fig.as_posix()})")

    if notes:
        lines.extend(["", "## 7. Engineer Review Notes & Risks", ""])
        for n in notes:
            lines.append(f"- {n}")

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Markdown CFD verification report from JSON outputs")
    parser.add_argument("--title", default="Ansys Fluent CFD Verification Report")
    parser.add_argument("--mesh-plan", type=Path)
    parser.add_argument("--mesh-check", type=Path)
    parser.add_argument("--case-audit", type=Path)
    parser.add_argument("--qa", type=Path)
    parser.add_argument("--gci", type=Path)
    parser.add_argument("--figure", type=Path, action="append", default=[])
    parser.add_argument("--note", action="append", default=[])
    parser.add_argument("--out", type=Path, required=True, help="Output Markdown report path")
    args = parser.parse_args()

    md = build_markdown_report(
        title=args.title,
        mesh_plan=_load_json(args.mesh_plan),
        mesh_check=_load_json(args.mesh_check),
        case_audit=_load_json(args.case_audit),
        qa_report=_load_json(args.qa),
        gci_report=_load_json(args.gci),
        figures=args.figure,
        notes=args.note,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(f"Report written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
