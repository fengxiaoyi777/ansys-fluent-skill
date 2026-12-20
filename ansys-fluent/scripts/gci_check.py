#!/usr/bin/env python3
"""ASME V&V 20 / Celik et al. (2008) Grid Convergence Index (GCI) calculator.

Evaluates CFD mesh independence from 3 systematically refined grids
(coarse -> medium -> fine) using Richardson extrapolation.

References:
- Roache, P. J. (1994). Perspective: A Method for Uniform Reporting of Grid
  Refinement Studies. ASME J. Fluids Eng., 116(3), 405-413.
- Celik, I. B., et al. (2008). Procedure for Estimation and Reporting of
  Uncertainty Due to Discretization in CFD Applications. ASME J. Fluids Eng.,
  130(7), 078001.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


def solve_apparent_order(e32: float, e21: float, r21: float, r32: float, max_iter: int = 200) -> float:
    """Solve for apparent order p via fixed-point iteration (Celik et al., 2008)."""
    s = 1.0 if (e32 / e21) > 0 else -1.0
    p = abs(math.log(abs(e32 / e21))) / math.log(r21)
    for _ in range(max_iter):
        q = math.log((r21 ** p - s) / (r32 ** p - s))
        p_new = abs(math.log(abs(e32 / e21)) + q) / math.log(r21)
        if abs(p_new - p) < 1e-8:
            return p_new
        p = 0.5 * p + 0.5 * p_new
    return p


def compute_gci(
    n_coarse: float,
    n_medium: float,
    n_fine: float,
    phi_coarse: float,
    phi_medium: float,
    phi_fine: float,
    dim: int = 3,
    safety_factor: float = 1.25,
    gci_gate_pct: float = 2.0,
) -> dict[str, Any]:
    if not (n_fine > n_medium > n_coarse > 0):
        raise ValueError("Cell counts must satisfy n_fine > n_medium > n_coarse > 0.")
    if dim not in (2, 3):
        raise ValueError("dim must be 2 or 3.")

    # Representative grid size ratio r = h_coarse / h_fine = (N_fine / N_coarse)^(1/dim)
    r21 = (n_fine / n_medium) ** (1.0 / dim)
    r32 = (n_medium / n_coarse) ** (1.0 / dim)

    e21 = phi_medium - phi_fine
    e32 = phi_coarse - phi_medium

    warnings: list[str] = []
    if r21 < 1.3 or r32 < 1.3:
        warnings.append(
            f"Refinement ratio r21={r21:.3f}, r32={r32:.3f}; ASME recommends r >= 1.3 for reliable GCI."
        )

    if abs(e21) < 1e-15 or abs(e32) < 1e-15:
        return {
            "status": "identical_solutions",
            "refinement_ratios": {"r21": round(r21, 4), "r32": round(r32, 4)},
            "gci_fine_21_pct": 0.0,
            "passed": True,
            "warnings": warnings,
        }

    convergence_ratio = e21 / e32
    if convergence_ratio < 0:
        convergence_type = "oscillatory"
        warnings.append("Oscillatory convergence detected (e21/e32 < 0); inspect local mesh/solver settings.")
    elif convergence_ratio < 1.0:
        convergence_type = "monotonic"
    else:
        convergence_type = "divergent"
        warnings.append("Divergent grid behavior detected (e21/e32 >= 1); mesh is not in asymptotic range.")

    p = solve_apparent_order(e32=e32, e21=e21, r21=r21, r32=r32)
    phi_ext_21 = ((r21 ** p) * phi_fine - phi_medium) / (r21 ** p - 1.0)
    ea_21 = abs((phi_fine - phi_medium) / phi_fine) if abs(phi_fine) > 1e-15 else 0.0
    ea_32 = abs((phi_medium - phi_coarse) / phi_medium) if abs(phi_medium) > 1e-15 else 0.0
    gci_21_pct = (safety_factor * ea_21 / (r21 ** p - 1.0)) * 100.0
    gci_32_pct = (safety_factor * ea_32 / (r32 ** p - 1.0)) * 100.0
    asymptotic_ratio = gci_32_pct / ((r21 ** p) * gci_21_pct) if gci_21_pct > 1e-12 else None

    passed = (convergence_type == "monotonic") and (gci_21_pct <= gci_gate_pct)

    return {
        "inputs": {
            "dim": dim,
            "cells": {"coarse": n_coarse, "medium": n_medium, "fine": n_fine},
            "phi": {"coarse": phi_coarse, "medium": phi_medium, "fine": phi_fine},
            "safety_factor": safety_factor,
            "gci_gate_pct": gci_gate_pct,
        },
        "results": {
            "r21": round(r21, 4),
            "r32": round(r32, 4),
            "convergence_type": convergence_type,
            "apparent_order_p": round(p, 4),
            "extrapolated_phi_21": float(f"{phi_ext_21:.6g}"),
            "approx_rel_error_21_pct": round(ea_21 * 100.0, 4),
            "gci_fine_21_pct": round(gci_21_pct, 4),
            "gci_med_32_pct": round(gci_32_pct, 4),
            "asymptotic_ratio": round(asymptotic_ratio, 4) if asymptotic_ratio is not None else None,
        },
        "passed": passed,
        "warnings": warnings,
        "citation": "Celik et al. (2008), ASME J. Fluids Eng. 130(7), 078001; Roache (1994), ASME JFE 116(3).",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ASME Grid Convergence Index (GCI) mesh-independence check")
    parser.add_argument("--cells", type=float, nargs=3, required=True, metavar=("N_COARSE", "N_MED", "N_FINE"))
    parser.add_argument("--phi", type=float, nargs=3, required=True, metavar=("PHI_COARSE", "PHI_MED", "PHI_FINE"))
    parser.add_argument("--dim", type=int, choices=[2, 3], default=3, help="Spatial dimension (2 or 3)")
    parser.add_argument("--gate-pct", type=float, default=2.0, help="Max acceptable GCI_fine (%) (default: 2.0)")
    parser.add_argument("--out", type=Path, help="Optional output JSON report path")
    args = parser.parse_args()

    res = compute_gci(
        n_coarse=args.cells[0],
        n_medium=args.cells[1],
        n_fine=args.cells[2],
        phi_coarse=args.phi[0],
        phi_medium=args.phi[1],
        phi_fine=args.phi[2],
        dim=args.dim,
        gci_gate_pct=args.gate_pct,
    )
    text = json.dumps(res, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if res["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
