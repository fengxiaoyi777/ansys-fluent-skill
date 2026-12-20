#!/usr/bin/env python3
"""Headless plotter for Ansys Fluent monitor (.out) and transcript (.trn) residuals.

Generates high-DPI PNG figures using Matplotlib's Agg backend (no GUI required).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any


RESIDUAL_HEADER_RE = re.compile(r"^\s*iter\s+continuity\b", re.I)
RESIDUAL_ROW_RE = re.compile(r"^\s*(\d+)\s+([0-9.eE+-]+(?:\s+[0-9.eE+-]+)+)")


def parse_monitor_series(path: Path) -> tuple[list[str], list[list[float]]]:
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

    if rows and not headers:
        headers = [f"col_{i}" for i in range(len(rows[0]))]
    return headers, rows


def parse_transcript_residuals(path: Path) -> tuple[list[str], list[list[float]]]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    headers: list[str] = []
    rows: list[list[float]] = []

    for line in lines:
        if RESIDUAL_HEADER_RE.match(line):
            tokens = line.split()
            # Drop trailing "time/iter" column if present
            if tokens and tokens[-1].lower() == "time/iter":
                tokens = tokens[:-1]
            headers = tokens
            continue
        if headers:
            m = RESIDUAL_ROW_RE.match(line)
            if m:
                parts = line.split()
                nums: list[float] = []
                for token in parts[: len(headers)]:
                    try:
                        nums.append(float(token))
                    except ValueError:
                        break
                if len(nums) >= 2:
                    rows.append(nums)

    return headers, rows


def plot_monitors(headers: list[str], rows: list[list[float]], out_png: Path) -> dict[str, Any]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not rows or len(rows[0]) < 2:
        raise ValueError("Monitor file must contain at least an x-axis column and one data column.")

    x_vals = [r[0] for r in rows]
    x_label = headers[0] if headers else "Iteration"
    n_series = len(rows[0]) - 1

    fig, axes = plt.subplots(n_series, 1, figsize=(9, max(3.2, 2.8 * n_series)), sharex=True)
    if n_series == 1:
        axes = [axes]

    plotted: list[str] = []
    for idx in range(n_series):
        col_idx = idx + 1
        name = headers[col_idx] if col_idx < len(headers) else f"monitor_{col_idx}"
        y_vals = [r[col_idx] for r in rows if col_idx < len(r)]
        ax = axes[idx]
        ax.plot(x_vals[: len(y_vals)], y_vals, linewidth=1.6, color="#1f77b4")
        ax.set_ylabel(name)
        ax.grid(True, linestyle="--", alpha=0.4)
        plotted.append(name)

    axes[-1].set_xlabel(x_label)
    fig.suptitle("Ansys Fluent Physical Monitor History", fontsize=12)
    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=180)
    plt.close(fig)
    return {"output": str(out_png), "series": plotted, "points": len(rows)}


def plot_residuals(headers: list[str], rows: list[list[float]], out_png: Path) -> dict[str, Any]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not rows or len(rows[0]) < 2:
        raise ValueError("No residual rows found in transcript.")

    iters = [r[0] for r in rows]
    n_cols = min(len(headers), min(len(r) for r in rows))
    fig, ax = plt.subplots(figsize=(9, 4.8))
    plotted: list[str] = []
    for col_idx in range(1, n_cols):
        name = headers[col_idx]
        y_vals = [max(r[col_idx], 1e-20) for r in rows]
        ax.semilogy(iters, y_vals, linewidth=1.4, label=name)
        plotted.append(name)

    ax.set_xlabel("Iteration")
    ax.set_ylabel("Scaled Residual")
    ax.set_title("Ansys Fluent Residual Convergence History")
    ax.grid(True, which="both", linestyle="--", alpha=0.4)
    ax.legend(loc="best", ncol=2, fontsize=8)
    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=180)
    plt.close(fig)
    return {"output": str(out_png), "series": plotted, "points": len(rows)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot Fluent monitor (.out) and transcript (.trn) histories")
    parser.add_argument("--monitor", type=Path, help="Path to Fluent report monitor (.out) file")
    parser.add_argument("--trn", type=Path, help="Path to Fluent transcript (.trn) file")
    parser.add_argument("--out-dir", type=Path, default=Path("report_figures"), help="Output directory for PNG plots")
    args = parser.parse_args()

    if not args.monitor and not args.trn:
        parser.error("Provide at least one of --monitor or --trn")

    if args.monitor:
        headers, rows = parse_monitor_series(args.monitor)
        info = plot_monitors(headers, rows, args.out_dir / "monitors_history.png")
        print(f"Saved monitor plot: {info['output']} ({info['points']} points)")

    if args.trn:
        headers, rows = parse_transcript_residuals(args.trn)
        if rows:
            info = plot_residuals(headers, rows, args.out_dir / "residuals_history.png")
            print(f"Saved residual plot: {info['output']} ({info['points']} points)")
        else:
            print("Warning: no residual table rows parsed from transcript.", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
