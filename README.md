# Ansys Fluent AI Agent Skill (`ansys-fluent`)

**English** | [简体中文](./README_CN.md)

[![CI](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Ansys Fluent](https://img.shields.io/badge/Ansys%20Fluent-2023%20R1%2B-orange.svg)](#compatibility)
[![Python](https://img.shields.io/badge/Python-3.10%20--%203.12-green.svg)](#installation--quick-start)

A structured, engineering-grade **AI Agent Skill** for **Ansys Fluent** CFD automation, standardization, and verification. Designed around a **"Criteria -> Execution -> Verification"** workflow so AI agents do not just generate scripts fast—they enforce real mesh quality gates, formula-backed boundary layer planning, parallel-safe UDFs, and conservation checks.

---

## Key Features

- **Formula-Backed Mesh & `y+` Planning (`scripts/mesh_plan.py`)**
  - Computes Reynolds number, skin-friction correlation (Schlichting / Petukhov), wall shear stress, first-layer height `y1`, boundary-layer thickness, and recommended prism layers with explicit formula citations and recorded assumptions (`mesh_plan.json`).
- **Version-Agnostic Fluent Headless Mesh Gate (`scripts/fluent_mesh_check.py`)**
  - Auto-discovers `fluent.exe` via `AWP_ROOT*` environment variables.
  - Runs headless `/mesh/check` and `/mesh/quality`, enforcing strict gates (`Negative Volumes == 0`, `Min Orthogonal Quality >= 0.10`, `Max Skewness <= 0.90`)—never lowering thresholds to hide bad meshes.
  - Built-in **ANSYS License Redline** (at most 1 retry on license errors; never modifies ANSYS installation or FlexLM settings) and `--compare` version-to-version quality diffs.
- **Transcript & Monitor QA Parser + Headless Plotter (`scripts/parse_fluent_qa.py`, `scripts/plot_fluent_monitors.py`)**
  - Scans `.trn` logs for divergence, floating-point exceptions, reversed flow, and net mass/heat flux balances, computes tail fluctuation statistics on `monitors.out`, and exports high-DPI PNG convergence/monitor plots via Matplotlib's headless `Agg` backend.
- **Modular Engineering Playbooks (`references/`)**
  - **Dual-Engine Meshing & Gating**: PyFluent Watertight Geometry (3D Poly-Hexcore + prism BL + Share Topology) + Gmsh (2D/2.5D), multi-domain topology checks, and Fast Pilot `y+` feedback loop.
  - **PyFluent Automation**: `ansys-fluent-core` session lifecycle (`try/finally`), Watertight meshing-to-solver workflow, and resumable DOE sweeps.
  - **Post-Processing & Visualization**: `pyfluent-visualization` headless 3D contours/vectors/XY plots, CGNS/CSV/PNG exports for ParaView, and pairing with Ansys's official `ansys/pyfluent-mcp`.
  - **TUI Journal Batching**: Non-interactive `/file/set-batch-options no yes no` header, autosave, steady/transient templates.
  - **C UDF Standards**: Macro selection, MPI parallel safety (`#if !RP_HOST`, `begin_c_loop_int`, `PRF_GRSUM1`), multiphase setup self-checks (`sg_mphase`, `mp_n`), and Windows built-in Clang compilation.
  - **Full-Physics QA Checklists**: Internal/external flow, CHT heat transfer & radiation, multiphase/species/combustion, and rotating machinery/dynamic mesh.

---

## Repository Structure

```text
ansys-fluent-skill/
├── README.md                              # English homepage
├── README_CN.md                           # Chinese homepage (简体中文)
├── CITATION.cff                           # GitHub citation metadata (CFF 1.2.0)
├── THIRD_PARTY_NOTICES.md                 # Third-party attributions & formula references
├── CONTRIBUTING.md                        # Contribution guidelines
├── CHANGELOG.md                           # Version changelog
├── LICENSE                                # MIT License
├── .github/workflows/ci.yml               # GitHub Actions CI matrix
└── ansys-fluent/                          # Drop-in Skill directory
    ├── SKILL.md                           # Main agent orchestrator & routing rules
    ├── references/
    │   ├── meshing-and-gating.md          # Dual-engine meshing, y+ planning & quality gates
    │   ├── pyfluent-automation.md         # PyFluent (ansys-fluent-core) & DOE guide
    │   ├── postprocessing-visualization.md # PyFluent-Visualization, CGNS export & pyfluent-mcp
    │   ├── tui-journal-batch.md           # Non-interactive TUI .jou batch guide
    │   ├── udf-standards.md               # C UDF authoring, MPI safety & sg_mphase checks
    │   └── physics-qa-and-postproc.md     # Multi-physics QA & convergence criteria
    ├── scripts/
    │   ├── mesh_plan.py                   # Formula-backed y+ & boundary-layer planner
    │   ├── fluent_mesh_check.py           # Headless Fluent mesh import & diff gate
    │   ├── parse_fluent_qa.py             # Transcript (.trn) & monitor (.out) QA parser
    │   └── plot_fluent_monitors.py        # Headless residual & monitor PNG plotter
    └── tests/
        └── test_fluent_skill.py           # Unit tests
```

---

## Installation & Quick Start

### 1. Download / Clone

```bash
git clone https://github.com/fengxiaoyi777/ansys-fluent-skill.git
```

Or click **Code -> Download ZIP** on GitHub.

### 2. Install into Your AI Agent

- **Antigravity (Global — all workspaces)**:
  Copy the `ansys-fluent/` folder into `~/.gemini/config/skills/ansys-fluent/`.
- **Project / Workspace-Specific**:
  Copy the `ansys-fluent/` folder into `<your-project>/.agents/skills/ansys-fluent/`.

### 3. Run Helper Scripts & Tests

```bash
# Run unit tests (Python 3.10+ standard library only)
python -m unittest discover -s ansys-fluent/tests -v

# Generate a formula-backed boundary-layer plan
python ansys-fluent/scripts/mesh_plan.py \
  --rho 1.225 --mu 1.7894e-5 --vel 10.0 --length 0.5 --yplus 1.0 --growth 1.2 \
  --flow-type external_flat_plate --out mesh_plan.json

# Run headless Fluent mesh import & quality gate (requires licensed Ansys Fluent)
python ansys-fluent/scripts/fluent_mesh_check.py \
  --mesh path/to/mesh.msh.h5 --dim 3ddp --nproc 2 --out mesh_check.json

# Parse Fluent transcript & monitor convergence
python ansys-fluent/scripts/parse_fluent_qa.py \
  --trn run_transcript.trn --monitor monitors.out
```

---

## Curated Open-Source Ecosystem & Acknowledgments

This skill is designed to work seamlessly alongside the official PyAnsys ecosystem and outstanding open-source CFD tools on GitHub:

| Project | License | Stage | How It Complements This Skill |
| :--- | :--- | :--- | :--- |
| [ansys/pyfluent](https://github.com/ansys/pyfluent) | MIT | Pre / Solve / Post | Official Pythonic interface (`ansys-fluent-core`) for Watertight meshing, solver setup, and DOE sweeps |
| [ansys/pyfluent-visualization](https://github.com/ansys/pyfluent-visualization) | MIT | Post-Processing | Official PyVista/Matplotlib library for headless 3D contours, vectors, streamlines, and XY plots |
| [ansys/pyfluent-mcp](https://github.com/ansys/pyfluent-mcp) | Apache-2.0 | AI Agent MCP | Official Ansys MCP server for live settings tree inspection, AST-sandboxed execution, case diffing, and screenshots |
| [ansys/pyfluent-examples](https://github.com/ansys/pyfluent-examples) | MIT | End-to-End | Official benchmark and application examples across meshing, physics, and post-processing |
| [cavoiie/fluent-cfd-skill](https://github.com/cavoiie/fluent-cfd-skill) | MIT | AI Agent Skill | Community AI/Codex skill for Fluent and PyFluent CFD workflows |
| [ESSS/multi-phase-checks](https://github.com/ESSS/multi-phase-checks) | No explicit license (reference only) | Multiphase UDF | Conceptual reference for Fluent's built-in `sg_mphase.h` variables (`sg_mphase`, `mp_n`; no code copied) |

### Methodology Inspiration

- **九根火柴 (WeChat Official Account, 2026-11-28)** — [*Agent跑前处理画网格 Skill，网格大佬帮我看看效果？*](https://mp.weixin.qq.com/s/vKHyf8Ctu_tiJga7GDwRxw): Inspired the *"Criteria -> Execution -> Verification"* governance framework, formula-backed mesh planning, strict Fluent ground-truth gating, version diffing, and ANSYS license redline (methodological inspiration only; all code in this repository is independently written).

For full bibliographic citations of empirical CFD correlations (Blasius 1908, Schlichting 1979, Petukhov 1970) and license/trademark attributions, see [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md). To cite this repository in academic or engineering reports, use GitHub's **"Cite this repository"** button powered by [CITATION.cff](./CITATION.cff).

---

## Compatibility

- **Ansys Fluent**: Tested with Ansys Fluent 2023 R1 (`v231`); auto-discovers any `AWP_ROOT*` version (`v231`, `v232`, `v241`, `v242`, `v251`, etc.).
- **PyFluent**: Recommended in an isolated Python 3.10–3.12 Conda/venv environment (`pip install "ansys-fluent-core>=0.20,<0.35" numpy pandas matplotlib`).
- **Disclaimer**: This is an independent community skill and is not affiliated with or endorsed by ANSYS, Inc. A valid local Ansys Fluent license is required to run Fluent solves.

## License

Released under the [MIT License](./LICENSE).
