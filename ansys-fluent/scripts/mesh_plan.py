#!/usr/bin/env python3
"""Compute CFD boundary-layer & mesh sizing plan with explicit formula citations.

Outputs a versioned JSON plan (mesh_plan.json) containing Reynolds number,
skin-friction correlation, first-layer height (y1), boundary layer thickness,
recommended layer count, and explicit engineering assumptions.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


def compute_mesh_plan(
    rho: float,
    mu: float,
    velocity: float,
    length: float,
    target_yplus: float = 1.0,
    growth_rate: float = 1.2,
    flow_type: str = "external_flat_plate",
    assumptions: list[str] | None = None,
) -> dict[str, Any]:
    if rho <= 0 or mu <= 0 or velocity <= 0 or length <= 0:
        raise ValueError("rho, mu, velocity, and length must all be positive.")
    if target_yplus <= 0 or growth_rate <= 1.0:
        raise ValueError("target_yplus must be > 0 and growth_rate must be > 1.0.")

    re = rho * velocity * length / mu

    # Skin friction coefficient Cf with explicit citation
    if flow_type == "internal_pipe":
        # Blasius / Petukhov smooth pipe correlation
        if re < 2300:
            cf = 16.0 / re
            cf_formula = "Laminar pipe: Cf = 16 / Re_D"
            delta_bl = 0.5 * length
            delta_formula = "Fully developed pipe radius: delta = D / 2"
        else:
            # Petukhov-style Darcy friction factor f -> Cf = f / 4
            f_darcy = (0.790 * math.log(re) - 1.64) ** (-2.0)
            cf = f_darcy / 4.0
            cf_formula = "Turbulent smooth pipe (Petukhov 1970): f = (0.79*ln(Re)-1.64)^-2, Cf = f/4"
            delta_bl = 0.5 * length
            delta_formula = "Internal duct half-hydraulic-diameter: delta = D_h / 2"
    else:
        # External turbulent flat plate (Schlichting 1979)
        if re < 5e5:
            cf = 0.664 / math.sqrt(re)
            cf_formula = "Laminar flat plate (Blasius): Cf = 0.664 / sqrt(Re_L)"
            delta_bl = 4.91 * length / math.sqrt(re)
            delta_formula = "Laminar flat plate (Blasius): delta = 4.91 * L / sqrt(Re_L)"
        else:
            cf = (2.0 * math.log10(re) - 0.65) ** (-2.3)
            cf_formula = "Turbulent flat plate (Schlichting 1979): Cf = (2*log10(Re_L) - 0.65)^-2.3"
            delta_bl = 0.37 * length * (re ** (-0.2))
            delta_formula = "Turbulent flat plate (1/7 power law): delta = 0.37 * L * Re_L^-0.2"

    tau_w = 0.5 * cf * rho * (velocity ** 2)
    u_tau = math.sqrt(tau_w / rho)
    # Fluent cell-center y+ uses half the first cell height: y_p = y1 / 2 -> y1 = 2 * y+ * mu / (rho * u_tau)
    y_p = target_yplus * mu / (rho * u_tau)
    first_layer_height = 2.0 * y_p

    # Geometric progression sum: H_total = y1 * (r^N - 1) / (r - 1) >= delta_bl
    target_bl_height = min(delta_bl, 0.25 * length) if flow_type == "internal_pipe" else delta_bl
    ratio_term = 1.0 + (target_bl_height / first_layer_height) * (growth_rate - 1.0)
    n_layers_raw = math.log(max(ratio_term, 1.0001)) / math.log(growth_rate)
    recommended_layers = max(5, min(35, math.ceil(n_layers_raw)))
    actual_total_height = first_layer_height * ((growth_rate ** recommended_layers) - 1.0) / (growth_rate - 1.0)
    last_layer_height = first_layer_height * (growth_rate ** (recommended_layers - 1))

    wall_treatment = (
        "Low-Re wall-resolved (k-omega SST / Enhanced Wall Treatment)"
        if target_yplus <= 5.0
        else "Wall-function (keep 30 < y+ < 300; avoid buffer layer 5-30)"
    )

    warnings: list[str] = []
    if 5.0 < target_yplus < 30.0:
        warnings.append(
            f"target_yplus={target_yplus} falls in the buffer layer (5..30); prefer y+ <= 1 or 30..100."
        )

    return {
        "inputs": {
            "rho_kg_m3": rho,
            "mu_pa_s": mu,
            "velocity_m_s": velocity,
            "characteristic_length_m": length,
            "target_yplus": target_yplus,
            "growth_rate": growth_rate,
            "flow_type": flow_type,
        },
        "derived": {
            "reynolds_number": round(re, 2),
            "skin_friction_cf": float(f"{cf:.6e}"),
            "wall_shear_stress_pa": float(f"{tau_w:.6e}"),
            "friction_velocity_m_s": float(f"{u_tau:.6e}"),
            "estimated_bl_thickness_m": float(f"{delta_bl:.6e}"),
            "first_layer_height_m": float(f"{first_layer_height:.6e}"),
            "first_layer_height_mm": round(first_layer_height * 1000.0, 6),
            "recommended_prism_layers": recommended_layers,
            "prism_total_height_m": float(f"{actual_total_height:.6e}"),
            "prism_last_layer_height_m": float(f"{last_layer_height:.6e}"),
        },
        "formulas": {
            "reynolds": "Re = rho * U * L / mu",
            "skin_friction": cf_formula,
            "boundary_layer_thickness": delta_formula,
            "first_cell_height": "y1 = 2 * y+ * mu / (rho * u_tau), where u_tau = sqrt(tau_w / rho) (cell-center convention)",
            "prism_total_height": "H = y1 * (r^N - 1) / (r - 1)",
        },
        "guidance": {
            "wall_treatment": wall_treatment,
            "pilot_solve_reminder": (
                "Empirical y1 is an initial estimate only. Always verify actual wall y+ "
                "(min/mean/p95/max) in Fluent after a 30-50 iteration pilot solve."
            ),
        },
        "assumptions": assumptions or [],
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate formula-backed CFD mesh & boundary-layer plan")
    parser.add_argument("--rho", type=float, required=True, help="Fluid density [kg/m^3]")
    parser.add_argument("--mu", type=float, required=True, help="Dynamic viscosity [Pa*s]")
    parser.add_argument("--vel", type=float, required=True, help="Reference velocity [m/s]")
    parser.add_argument("--length", type=float, required=True, help="Characteristic length or Dh [m]")
    parser.add_argument("--yplus", type=float, default=1.0, help="Target y+ (default: 1.0)")
    parser.add_argument("--growth", type=float, default=1.2, help="Boundary layer growth rate (default: 1.2)")
    parser.add_argument(
        "--flow-type",
        choices=["external_flat_plate", "internal_pipe"],
        default="external_flat_plate",
        help="Correlation family",
    )
    parser.add_argument("--assumption", action="append", default=[], help="Explicit geometric/physical assumption")
    parser.add_argument("--out", type=Path, help="Optional output JSON path (e.g. config/mesh_plan.json)")
    args = parser.parse_args()

    plan = compute_mesh_plan(
        rho=args.rho,
        mu=args.mu,
        velocity=args.vel,
        length=args.length,
        target_yplus=args.yplus,
        growth_rate=args.growth,
        flow_type=args.flow_type,
        assumptions=args.assumption,
    )

    text = json.dumps(plan, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
