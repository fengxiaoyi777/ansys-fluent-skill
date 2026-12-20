#!/usr/bin/env python3
"""Parse Ansys Fluent transcript (.trn) and report monitor (.out) files for QA checks."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


WARNING_PATTERNS = {
    "divergence": re.compile(r"divergence detected|floating point exception|amg solver.*diverged", re.I),
    "error": re.compile(r"^\s*Error:", re.I | re.M),
    "reversed_flow": re.compile(r"reversed flow", re.I),
    "turbulent_viscosity_limited": re.compile(r"turbulent viscosity limited", re.I),
    "negative_volume": re.compile(r"negative volume", re.I),
}


def parse_transcript(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: dict[str, int] = {}
    for key, pat in WARNING_PATTERNS.items():
        findings[key] = len(pat.findall(text))

    # Extract mass flow and heat transfer Net lines if present
    net_matches = re.findall(
        r"Net\s+([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)",
        text,
    )
    # Extract minimum orthogonal quality / max skewness if /mesh/quality was run
    ortho = re.search(r"Minimum Orthogonal Quality\s*=\s*([0-9.eE+-]+)", text)
    skew = re.search(r"Maximum Skewness\s*=\s*([0-9.eE+-]+)", text)

    return {
        "transcript": str(path),
        "warnings_count": findings,
        "min_orthogonal_quality": float(ortho.group(1)) if ortho else None,
        "max_skewness": float(skew.group(1)) if skew else None,
        "net_flux_values": [float(v) for v in net_matches],
        "has_fatal_error": bool(findings["divergence"] or findings["error"] or findings["negative_volume"]),
    }


def parse_monitor_out(path: Path, tail_n: int = 50) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    headers: list[str] = []
    rows: list[list[float]] = []

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('"'):
            continue
        if stripped.startswith("("):
            headers = re.findall(r'"([^"]+)"', stripped)
            continue
        parts = stripped.split()
        try:
            vals = [float(p) for p in parts]
            if vals:
                rows.append(vals)
        except ValueError:
            continue

    summary: dict[str, Any] = {
        "monitor_file": str(path),
        "row_count": len(rows),
        "headers": headers,
        "tail_stats": {},
    }
    if not rows:
        return summary

    tail = rows[-tail_n:]
    ncols = len(tail[0])
    for idx in range(ncols):
        col_name = headers[idx] if idx < len(headers) else f"col_{idx}"
        vals = [r[idx] for r in tail if idx < len(r)]
        if not vals:
            continue
        mean_v = sum(vals) / len(vals)
        span_v = max(vals) - min(vals)
        rel_fluct_pct = (span_v / abs(mean_v) * 100.0) if abs(mean_v) > 1e-15 else 0.0
        summary["tail_stats"][col_name] = {
            "last": vals[-1],
            "tail_mean": mean_v,
            "tail_span": span_v,
            "tail_fluctuation_pct": round(rel_fluct_pct, 4),
        }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Ansys Fluent transcript & monitor QA parser")
    parser.add_argument("--trn", type=Path, help="Path to Fluent transcript (.trn) file")
    parser.add_argument("--monitor", type=Path, help="Path to Fluent report monitor (.out) file")
    parser.add_argument("--tail", type=int, default=50, help="Number of tail samples for fluctuation check")
    args = parser.parse_args()

    result: dict[str, Any] = {}
    if args.trn:
        result["transcript_qa"] = parse_transcript(args.trn)
    if args.monitor:
        result["monitor_qa"] = parse_monitor_out(args.monitor, tail_n=args.tail)
    if not result:
        parser.error("Provide at least one of --trn or --monitor")

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
