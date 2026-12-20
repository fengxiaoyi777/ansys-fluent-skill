#!/usr/bin/env python3
"""Resumable multi-case DOE / parametric sweep runner for Ansys Fluent (PyFluent).

Reads a CSV or JSON table of operating points, isolates each run in its own
subdirectory (`runs/<case_id>/`), supports `--resume` to skip completed cases
and `--dry-run` to validate the DOE matrix without launching Fluent.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


def load_doe_table(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON DOE table must be a list of case objects.")
        return data
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
    if not rows:
        raise ValueError("DOE CSV table is empty.")
    return rows


def plan_doe_runs(
    cases: list[dict[str, Any]],
    out_root: Path,
    resume: bool = True,
) -> list[dict[str, Any]]:
    planned: list[dict[str, Any]] = []
    for idx, row in enumerate(cases, start=1):
        case_id = str(row.get("case_id") or f"case_{idx:03d}")
        case_dir = out_root / case_id
        summary_file = case_dir / "summary.json"
        skip = False
        if resume and summary_file.is_file():
            try:
                prev = json.loads(summary_file.read_text(encoding="utf-8"))
                skip = bool(prev.get("completed", False))
            except Exception:
                skip = False
        planned.append(
            {
                "case_id": case_id,
                "case_dir": str(case_dir),
                "skip": skip,
                "params": row,
            }
        )
    return planned


def run_pyfluent_doe(
    base_case: Path,
    planned: list[dict[str, Any]],
    out_root: Path,
    product_version: str | None = None,
    nproc: int = 4,
    iterations: int = 300,
    inlet_name: str = "inlet",
) -> Path:
    import ansys.fluent.core as pyfluent

    launch_kwargs: dict[str, Any] = {
        "mode": "solver",
        "precision": "double",
        "processor_count": nproc,
        "show_gui": False,
        "cleanup_on_exit": True,
    }
    if product_version:
        launch_kwargs["product_version"] = product_version

    results_rows: list[dict[str, Any]] = []
    solver = pyfluent.launch_fluent(**launch_kwargs)
    try:
        for item in planned:
            case_id = item["case_id"]
            case_dir = Path(item["case_dir"])
            case_dir.mkdir(parents=True, exist_ok=True)
            summary_path = case_dir / "summary.json"

            if item["skip"] and summary_path.is_file():
                results_rows.append(json.loads(summary_path.read_text(encoding="utf-8")))
                continue

            params = item["params"]
            solver.file.read_case(file_name=str(base_case.resolve()))

            # Apply standard velocity-inlet parameter if provided in DOE table
            if "velocity_m_s" in params and params["velocity_m_s"] != "":
                vel = float(params["velocity_m_s"])
                solver.tui.define.boundary_conditions.set.velocity_inlet(
                    inlet_name, (), "vmag", "no", vel, "quit"
                )
            if "temperature_k" in params and params["temperature_k"] != "":
                temp = float(params["temperature_k"])
                solver.tui.define.boundary_conditions.set.velocity_inlet(
                    inlet_name, (), "temperature", "no", temp, "quit"
                )

            solver.solution.initialization.hybrid_initialize()
            solver.solution.run_calculation.iterate(iter_count=iterations)
            out_case = case_dir / f"{case_id}.cas.h5"
            solver.file.write_case_data(file_name=str(out_case))

            record = {
                "case_id": case_id,
                "completed": True,
                "output_case": str(out_case),
                **params,
            }
            summary_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            results_rows.append(record)
    finally:
        solver.exit()

    csv_path = out_root / "doe_results.csv"
    if results_rows:
        fieldnames = list(results_rows[0].keys())
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results_rows)
    return csv_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Resumable PyFluent DOE parametric sweep runner")
    parser.add_argument("--table", type=Path, required=True, help="Input DOE .csv or .json file")
    parser.add_argument("--base-case", type=Path, help="Base Fluent .cas.h5 file (required unless --dry-run)")
    parser.add_argument("--out-dir", type=Path, default=Path("doe_runs"), help="Root output directory")
    parser.add_argument("--inlet", default="inlet", help="Inlet boundary zone name (default: inlet)")
    parser.add_argument("--nproc", type=int, default=4)
    parser.add_argument("--iters", type=int, default=300)
    parser.add_argument("--version", default=None, help="Optional Fluent version, e.g. 23.1.0")
    parser.add_argument("--no-resume", action="store_true", help="Re-run all cases even if summary.json exists")
    parser.add_argument("--dry-run", action="store_true", help="Validate DOE table and print run plan only")
    args = parser.parse_args()

    cases = load_doe_table(args.table)
    planned = plan_doe_runs(cases, args.out_dir, resume=not args.no_resume)

    if args.dry_run:
        print(json.dumps({"dry_run": True, "total_cases": len(planned), "plan": planned}, indent=2, ensure_ascii=False))
        return 0

    if not args.base_case or not args.base_case.is_file():
        parser.error("--base-case is required and must exist when not using --dry-run")

    csv_path = run_pyfluent_doe(
        base_case=args.base_case,
        planned=planned,
        out_root=args.out_dir,
        product_version=args.version,
        nproc=args.nproc,
        iterations=args.iters,
        inlet_name=args.inlet,
    )
    print(f"DOE sweep complete. Summary written to {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
