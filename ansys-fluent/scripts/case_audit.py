#!/usr/bin/env python3
"""Static setup audit for Ansys Fluent case summaries and transcripts.

Inspects Fluent `/report/summary` or `.trn` text for common CFD setup pitfalls
(precision, turbulence model, discretization order, under-relaxation extremes,
missing outlet/inlet boundaries, negative/zero properties) and emits a
Red / Yellow / Green JSON engineering audit report.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def audit_fluent_summary(text: str) -> dict[str, Any]:
    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str, recommendation: str) -> None:
        findings.append(
            {
                "level": level,  # RED | YELLOW | GREEN
                "code": code,
                "message": message,
                "recommendation": recommendation,
            }
        )

    # 1. Precision check
    if re.search(r"single[- ]precision|3d\b(?!dp)|2d\b(?!dp)", text, re.I) and not re.search(
        r"double[- ]precision|3ddp|2ddp", text, re.I
    ):
        add(
            "YELLOW",
            "PRECISION",
            "Single-precision solver detected or double precision not confirmed.",
            "Prefer double precision (3ddp/2ddp) for CHT, multiphase, thin gaps, and high-aspect-ratio meshes.",
        )
    else:
        add("GREEN", "PRECISION", "Double precision or unspecified standard setup.", "OK")

    # 2. Discretization order check
    first_order_hits = re.findall(r"(?:Momentum|Energy|Turbulent[^\n]*)\s+First Order Upwind", text, re.I)
    if first_order_hits:
        add(
            "YELLOW",
            "FIRST_ORDER_SCHEME",
            f"First-order upwind detected on {len(first_order_hits)} equation(s).",
            "Use First Order Upwind only for startup; switch to Second Order Upwind for production results.",
        )
    elif re.search(r"Second Order Upwind|QUICK|MUSCL", text, re.I):
        add("GREEN", "DISCRETIZATION", "Second-order (or higher) spatial discretization detected.", "OK")

    # 3. Under-relaxation factor (URF) extremes
    urf_matches = re.findall(
        r"(Pressure|Momentum|Energy|Density|Body Forces|Turbulent Kinetic Energy)\s+([0-9]*\.?[0-9]+)",
        text,
        re.I,
    )
    low_urfs = [(k, float(v)) for k, v in urf_matches if float(v) < 0.1]
    if low_urfs:
        add(
            "YELLOW",
            "EXTREME_LOW_URF",
            f"Very low under-relaxation factor(s) detected: {low_urfs}.",
            "Ultra-low URF masks divergence; inspect mesh quality and boundary units instead of forcing URF < 0.1.",
        )

    # 4. Boundary condition completeness
    has_inlet = bool(re.search(r"velocity-inlet|mass-flow-inlet|pressure-inlet", text, re.I))
    has_outlet = bool(re.search(r"pressure-outlet|outflow|mass-flow-outlet", text, re.I))
    if has_inlet and not has_outlet:
        add(
            "RED",
            "MISSING_OUTLET",
            "Inlet boundary found without a matching outlet boundary.",
            "Define a pressure-outlet or mass-flow-outlet to satisfy global mass conservation.",
        )
    elif has_outlet and not has_inlet:
        add(
            "YELLOW",
            "MISSING_INLET",
            "Outlet boundary found without an explicit inlet boundary.",
            "Verify whether this is a closed/natural-convection domain or if an inlet BC is missing.",
        )
    elif has_inlet and has_outlet:
        add("GREEN", "BOUNDARY_PAIRING", "Both inlet and outlet boundary types are present.", "OK")

    # 5. Turbulence model check
    if re.search(r"Standard k-epsilon", text, re.I):
        add(
            "YELLOW",
            "STD_KEPSILON",
            "Standard k-epsilon turbulence model detected.",
            "Prefer k-omega SST (or Realizable k-epsilon with Enhanced Wall Treatment) for separated or CHT flows.",
        )
    elif re.search(r"SST k-omega|k-omega SST|Realizable k-epsilon|Laminar", text, re.I):
        add("GREEN", "TURBULENCE_MODEL", "Recommended viscous/turbulence model detected.", "OK")

    # 6. Fatal solver / mesh errors
    if re.search(r"negative\s+(?:cell\s+)?volume|floating point exception|divergence detected", text, re.I):
        add(
            "RED",
            "FATAL_ERROR_IN_LOG",
            "Fatal mesh or solver divergence error found in text.",
            "Fix mesh quality or boundary units before proceeding; consult references/convergence-diagnostics.md.",
        )

    red_count = sum(1 for f in findings if f["level"] == "RED")
    yellow_count = sum(1 for f in findings if f["level"] == "YELLOW")
    green_count = sum(1 for f in findings if f["level"] == "GREEN")
    overall = "RED" if red_count > 0 else ("YELLOW" if yellow_count > 0 else "GREEN")

    return {
        "overall_status": overall,
        "counts": {"red": red_count, "yellow": yellow_count, "green": green_count},
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Static engineering audit for Fluent summary/transcript")
    parser.add_argument("--input", type=Path, required=True, help="Path to Fluent /report/summary or .trn file")
    parser.add_argument("--out", type=Path, help="Optional output JSON audit report path")
    args = parser.parse_args()

    text = args.input.read_text(encoding="utf-8", errors="replace")
    report = audit_fluent_summary(text)
    report["source_file"] = str(args.input)

    out_text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(out_text + "\n", encoding="utf-8")
    print(out_text)
    return 2 if report["overall_status"] == "RED" else 0


if __name__ == "__main__":
    sys.exit(main())
