#!/usr/bin/env python3
"""Headless 3D contour & vector post-processing via ansys-fluent-visualization.

Loads a solved Fluent .cas.h5 / .dat.h5 pair, creates a mid-plane (xy/yz/xz),
renders high-resolution contour and optional velocity vector PNGs off-screen
using PyVista, and safely exits Fluent in a try/finally block.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


PLANE_METHODS = {
    "xy": ("xy-plane", "z"),
    "yz": ("yz-plane", "x"),
    "xz": ("zx-plane", "y"),
}


def build_viz_plan(
    case_path: Path,
    field: str = "velocity-magnitude",
    plane: str = "xy",
    offset: float = 0.0,
    with_vectors: bool = False,
    out_dir: Path = Path("viz_outputs"),
) -> dict[str, Any]:
    if plane not in PLANE_METHODS:
        raise ValueError(f"Unsupported plane '{plane}'; choose from {sorted(PLANE_METHODS)}")
    method, axis = PLANE_METHODS[plane]
    return {
        "case_path": str(case_path),
        "field": field,
        "plane": plane,
        "creation_method": method,
        "axis": axis,
        "offset_m": offset,
        "with_vectors": with_vectors,
        "contour_png": str(out_dir / f"contour_{field}_{plane}.png"),
        "vector_png": str(out_dir / f"vectors_{plane}.png") if with_vectors else None,
    }


def execute_visualization(
    plan: dict[str, Any],
    data_path: Path | None = None,
    product_version: str | None = None,
    nproc: int = 2,
) -> dict[str, Any]:
    import pyvista as pv
    import ansys.fluent.core as pyfluent
    from ansys.fluent.visualization import Graphics
    from ansys.fluent.visualization.pyvista import pyvista_windows_manager

    pv.OFF_SCREEN = True
    out_dir = Path(plan["contour_png"]).parent
    out_dir.mkdir(parents=True, exist_ok=True)

    launch_kwargs: dict[str, Any] = {
        "mode": "solver",
        "precision": "double",
        "processor_count": nproc,
        "show_gui": False,
        "cleanup_on_exit": True,
    }
    if product_version:
        launch_kwargs["product_version"] = product_version

    solver = pyfluent.launch_fluent(**launch_kwargs)
    try:
        if data_path and data_path.is_file():
            solver.file.read_case_data(file_name=str(Path(plan["case_path"]).resolve()))
        else:
            solver.file.read_case_data(file_name=str(Path(plan["case_path"]).resolve()))

        graphics = Graphics(session=solver)
        surf_name = f"cut_{plan['plane']}"
        surf = graphics.Surfaces[surf_name]
        surf.definition.type = "plane-surface"
        surf.definition.plane_surface.creation_method = plan["creation_method"]
        setattr(surf.definition.plane_surface, plan["axis"], plan["offset_m"])

        contour = graphics.Contours["field_contour"]
        contour.field = plan["field"]
        contour.surfaces_list = [surf_name]
        contour.display("win_contour")
        pyvista_windows_manager.save_graphic("win_contour", plan["contour_png"])

        if plan["with_vectors"] and plan["vector_png"]:
            vec = graphics.Vectors["vel_vectors"]
            vec.surfaces_list = [surf_name]
            vec.display("win_vectors")
            pyvista_windows_manager.save_graphic("win_vectors", plan["vector_png"])
    finally:
        solver.exit()

    return {"status": "ok", **plan}


def main() -> int:
    parser = argparse.ArgumentParser(description="Headless 3D Fluent contour/vector renderer via pyfluent-visualization")
    parser.add_argument("--case", type=Path, required=True, help="Solved Fluent .cas.h5 path (matching .dat.h5 alongside)")
    parser.add_argument("--data", type=Path, help="Optional explicit .dat.h5 path")
    parser.add_argument("--field", default="velocity-magnitude", help="Field variable to plot (default: velocity-magnitude)")
    parser.add_argument("--plane", choices=["xy", "yz", "xz"], default="xy", help="Cut plane orientation")
    parser.add_argument("--offset", type=float, default=0.0, help="Plane coordinate offset in meters")
    parser.add_argument("--vectors", action="store_true", help="Also render velocity vectors on the cut plane")
    parser.add_argument("--out-dir", type=Path, default=Path("viz_outputs"))
    parser.add_argument("--nproc", type=int, default=2)
    parser.add_argument("--version", default=None, help="Optional Fluent version, e.g. 23.1.0")
    parser.add_argument("--dry-run", action="store_true", help="Print visualization plan JSON without launching Fluent")
    args = parser.parse_args()

    plan = build_viz_plan(
        case_path=args.case,
        field=args.field,
        plane=args.plane,
        offset=args.offset,
        with_vectors=args.vectors,
        out_dir=args.out_dir,
    )
    if args.dry_run:
        print(json.dumps({"dry_run": True, **plan}, indent=2, ensure_ascii=False))
        return 0

    result = execute_visualization(plan, data_path=args.data, product_version=args.version, nproc=args.nproc)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
