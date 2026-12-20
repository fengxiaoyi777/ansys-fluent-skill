#!/usr/bin/env python3
"""Version-agnostic Ansys Fluent headless mesh import & quality gate (R23 / v231+).

Enforces strict engineering gates:
- Auto-discovers fluent.exe via AWP_ROOT* (prefers AWP_ROOT231 when present).
- ANSYS License Redline: retries at most once on license errors; never modifies
  ANSYS installation or license configuration.
- Strict Quality Gate: reports exact Fluent Orthogonal Quality / Skewness /
  Aspect Ratio / Negative Volumes and never lowers thresholds to mask failures.
- Supports version-to-version diffing via --compare <previous_report.json>.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


LICENSE_ERROR_RE = re.compile(
    r"license|ansyslmd|flexlm|checkout failed|no such feature|capability.*not available",
    re.I,
)


def discover_fluent_exe() -> tuple[str | None, str | None]:
    """Find fluent.exe from AWP_ROOT* env vars (preferring AWP_ROOT231)."""
    awp_vars = sorted(
        [(k, v) for k, v in os.environ.items() if re.fullmatch(r"AWP_ROOT\d+", k) and v],
        key=lambda kv: (kv[0] != "AWP_ROOT231", kv[0]),
    )
    for var_name, root in awp_vars:
        cand = Path(root) / "fluent" / "ntbin" / "win64" / "fluent.exe"
        if cand.is_file():
            return str(cand), var_name
    return None, None


def build_check_journal(mesh_path: Path, trn_path: Path) -> str:
    mesh_posix = mesh_path.resolve().as_posix()
    trn_posix = trn_path.resolve().as_posix()
    read_cmd = (
        f'/file/read-case "{mesh_posix}"'
        if mesh_path.suffix.lower() in {".cas", ".h5"} and ".cas" in mesh_path.name.lower()
        else f'/file/read-mesh "{mesh_posix}"'
    )
    return "\n".join(
        [
            "/file/set-batch-options no yes no",
            f'/file/start-transcript "{trn_posix}"',
            read_cmd,
            "/mesh/check",
            "/mesh/quality",
            "/report/summary yes",
            "/file/stop-transcript",
            "/exit yes",
            "",
        ]
    )


def parse_fluent_mesh_transcript(text: str) -> dict[str, Any]:
    ortho = re.search(r"Minimum Orthogonal Quality\s*=\s*([0-9.eE+-]+)", text)
    skew = re.search(r"Maximum Skewness\s*=\s*([0-9.eE+-]+)", text)
    aspect = re.search(r"Maximum Aspect Ratio\s*=\s*([0-9.eE+-]+)", text)
    cells = re.search(r"^\s*(\d+)\s+(?:mixed|tetrahedral|hexahedral|polyhedral|triangular|quadrilateral)?\s*cells", text, re.I | re.M)
    neg_vol = len(re.findall(r"negative\s+(?:cell\s+)?volume", text, re.I))
    left_handed = len(re.findall(r"left-handed\s+face", text, re.I))
    errors = re.findall(r"^\s*Error:.*$", text, re.I | re.M)
    license_hit = bool(LICENSE_ERROR_RE.search(text))

    return {
        "min_orthogonal_quality": float(ortho.group(1)) if ortho else None,
        "max_skewness": float(skew.group(1)) if skew else None,
        "max_aspect_ratio": float(aspect.group(1)) if aspect else None,
        "cell_count": int(cells.group(1)) if cells else None,
        "negative_volume_mentions": neg_vol,
        "left_handed_face_mentions": left_handed,
        "error_lines": errors[:10],
        "license_error_detected": license_hit,
    }


def evaluate_gate(
    metrics: dict[str, Any],
    min_oq_threshold: float = 0.10,
    max_skew_threshold: float = 0.90,
) -> dict[str, Any]:
    reasons: list[str] = []
    if metrics.get("negative_volume_mentions", 0) > 0:
        reasons.append(f"Negative volumes detected ({metrics['negative_volume_mentions']} mentions).")
    if metrics.get("left_handed_face_mentions", 0) > 0:
        reasons.append(f"Left-handed faces detected ({metrics['left_handed_face_mentions']} mentions).")

    oq = metrics.get("min_orthogonal_quality")
    if oq is None:
        reasons.append("Minimum Orthogonal Quality missing from Fluent transcript.")
    elif oq < min_oq_threshold:
        reasons.append(f"Minimum Orthogonal Quality {oq:.4f} < gate {min_oq_threshold:.4f}.")

    skew = metrics.get("max_skewness")
    if skew is not None and skew > max_skew_threshold:
        reasons.append(f"Maximum Skewness {skew:.4f} > gate {max_skew_threshold:.4f}.")

    if metrics.get("error_lines"):
        reasons.append(f"Fluent reported {len(metrics['error_lines'])} Error line(s).")

    return {
        "passed": len(reasons) == 0,
        "thresholds": {
            "min_orthogonal_quality": min_oq_threshold,
            "max_skewness": max_skew_threshold,
            "negative_volumes": 0,
        },
        "failure_reasons": reasons,
    }


def compare_reports(current: dict[str, Any], previous: dict[str, Any]) -> dict[str, Any]:
    cur_m = current.get("metrics", {})
    prev_m = previous.get("metrics", {})
    deltas: dict[str, Any] = {}
    for key in ("min_orthogonal_quality", "max_skewness", "max_aspect_ratio", "cell_count"):
        c_val = cur_m.get(key)
        p_val = prev_m.get(key)
        if isinstance(c_val, (int, float)) and isinstance(p_val, (int, float)):
            deltas[key] = {
                "previous": p_val,
                "current": c_val,
                "delta": round(c_val - p_val, 6),
            }
    return deltas


def run_fluent_check(
    mesh_path: Path,
    dim: str = "3ddp",
    nproc: int = 2,
    timeout_s: int = 300,
    min_oq: float = 0.10,
    max_skew: float = 0.90,
) -> dict[str, Any]:
    fluent_exe, env_var = discover_fluent_exe()
    if not fluent_exe:
        return {
            "status": "unavailable",
            "error": "No fluent.exe found via AWP_ROOT* environment variables.",
        }

    # ANSYS License Redline: at most 1 retry (total 2 attempts)
    last_result: dict[str, Any] = {}
    for attempt in (1, 2):
        with tempfile.TemporaryDirectory(prefix="fluent_mesh_check_") as tmpdir:
            tmp = Path(tmpdir)
            jou_path = tmp / "check_mesh.jou"
            trn_path = tmp / "check_mesh.trn"
            jou_path.write_text(build_check_journal(mesh_path, trn_path), encoding="utf-8")

            cmd = [fluent_exe, dim, "-g", f"-t{nproc}", "-i", str(jou_path)]
            proc = subprocess.run(
                cmd,
                cwd=str(tmp),
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            trn_text = trn_path.read_text(encoding="utf-8", errors="replace") if trn_path.is_file() else ""
            combined = trn_text + "\n" + proc.stdout + "\n" + proc.stderr
            metrics = parse_fluent_mesh_transcript(combined)
            gate = evaluate_gate(metrics, min_oq_threshold=min_oq, max_skew_threshold=max_skew)

            last_result = {
                "status": "ok" if proc.returncode == 0 else "solver_error",
                "attempt": attempt,
                "fluent_exe": fluent_exe,
                "awp_env_var": env_var,
                "mesh_path": str(mesh_path),
                "dimension": dim,
                "returncode": proc.returncode,
                "metrics": metrics,
                "gate": gate,
            }
            if metrics["license_error_detected"] and attempt == 1:
                continue
            if metrics["license_error_detected"] and attempt == 2:
                last_result["status"] = "license_error"
                last_result["redline_note"] = (
                    "ANSYS license failed after 1 retry. Stopping per redline; "
                    "do not modify ANSYS installation or license configuration."
                )
                last_result["raw_stderr_tail"] = (proc.stderr or proc.stdout)[-1500:]
            return last_result

    return last_result


def main() -> int:
    parser = argparse.ArgumentParser(description="Fluent headless mesh import & quality gate")
    parser.add_argument("--mesh", type=Path, help="Path to .msh / .msh.h5 / .cas.h5 file")
    parser.add_argument("--parse-trn", type=Path, help="Offline mode: parse an existing Fluent .trn file")
    parser.add_argument("--dim", choices=["2d", "2ddp", "3d", "3ddp"], default="3ddp")
    parser.add_argument("--nproc", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--min-oq", type=float, default=0.10, help="Strict Min Orthogonal Quality gate")
    parser.add_argument("--max-skew", type=float, default=0.90, help="Strict Max Skewness gate")
    parser.add_argument("--compare", type=Path, help="Optional previous report JSON to compute quality deltas")
    parser.add_argument("--out", type=Path, help="Optional output JSON report path")
    args = parser.parse_args()

    if args.parse_trn:
        text = args.parse_trn.read_text(encoding="utf-8", errors="replace")
        metrics = parse_fluent_mesh_transcript(text)
        report: dict[str, Any] = {
            "status": "ok",
            "mode": "offline_transcript_parse",
            "transcript_path": str(args.parse_trn),
            "metrics": metrics,
            "gate": evaluate_gate(metrics, min_oq_threshold=args.min_oq, max_skew_threshold=args.max_skew),
        }
    elif args.mesh:
        report = run_fluent_check(
            mesh_path=args.mesh,
            dim=args.dim,
            nproc=args.nproc,
            timeout_s=args.timeout,
            min_oq=args.min_oq,
            max_skew=args.max_skew,
        )
    else:
        parser.error("Provide either --mesh or --parse-trn")

    if args.compare and args.compare.is_file():
        prev = json.loads(args.compare.read_text(encoding="utf-8"))
        report["diff_vs_previous"] = compare_reports(report, prev)

    text_out = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text_out + "\n", encoding="utf-8")
    print(text_out)

    passed = report.get("gate", {}).get("passed", False)
    return 0 if (report.get("status") == "ok" and passed) else 2


if __name__ == "__main__":
    sys.exit(main())
