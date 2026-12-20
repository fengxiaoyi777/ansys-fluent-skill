# Ansys Fluent AI Agent Skill (`ansys-fluent`)

**English** | [简体中文](./README_CN.md)

[![CI](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Ansys Fluent](https://img.shields.io/badge/Ansys%20Fluent-2023%20R1%2B-orange.svg)](#compatibility--disclaimer)
[![Python](https://img.shields.io/badge/Python-3.10--3.12-green.svg)](#installation--quick-start)

> An engineering-grade **AI Agent Skill** for **Ansys Fluent** CFD automation built around a **"Criteria -> Execution -> Verification"** workflow—covering formula-backed mesh planning, headless quality gates, parallel-safe C UDFs, and automated post-processing.

---

## Core Capabilities

| Stage | Capabilities | Engineering Gates & Standards | Key Files |
| :--- | :--- | :--- | :--- |
| **Mesh & y+ Planning** | Computes Reynolds number, skin friction, first-layer height y1, BL thickness, and prism layer count | Explicit formula citations & recorded assumptions; automatic buffer-layer warning (5 < y+ < 30) | [mesh_plan.py](./ansys-fluent/scripts/mesh_plan.py) |
| **Headless Mesh Gate** | Auto-discovers local Fluent via `AWP_ROOT`, runs headless mesh checks, and computes version diffs | Strict gates: 0 negative volumes, Min OQ >= 0.10, Max Skewness <= 0.90 (never lowered to mask failures) | [fluent_mesh_check.py](./ansys-fluent/scripts/fluent_mesh_check.py) |
| **Automated Solving & DOE** | Resumable PyFluent DOE sweeps, Watertight workflows, TUI batching, and static case audits | Red/Yellow/Green setup checks, resumable runs, non-interactive header, and ANSYS license redline | [doe_runner.py](./ansys-fluent/scripts/doe_runner.py) / [case_audit.py](./ansys-fluent/scripts/case_audit.py) |
| **C UDF Standards** | Macro selection, MPI parallel safety, Windows built-in Clang compilation, and hooking | Enforces host/node isolation, global reductions, and multiphase setup self-checks | [udf-standards.md](./ansys-fluent/references/udf-standards.md) |
| **Post-Processing & Reports** | Headless 3D contour/vector rendering, QA parsing, PNG plotting, ASME GCI, and Markdown reports | 3-factor convergence gate, Fluent Doctor diagnostics, and one-command verification report builder | [post_visualize.py](./ansys-fluent/scripts/post_visualize.py) / [build_report.py](./ansys-fluent/scripts/build_report.py) / [gci_check.py](./ansys-fluent/scripts/gci_check.py) |

### Meshing Strategy & Physics Coverage

- **Dual-Engine Meshing**: PyFluent Watertight Geometry (Poly-Hexcore + prism boundary layers + Share Topology) for 3D complex/CHT/rotating models; Gmsh for lightweight 2D/2.5D benchmarks—with Fluent's real import metrics always serving as ground truth.
- **Multi-Physics QA Checklists**: Internal/external turbulence, conjugate heat transfer & radiation (CHT / S2S / DO), multiphase/species/combustion (VOF / DPM / Eulerian), and rotating/dynamic meshes (MRF / Sliding / Dynamic Mesh).
- **Fast Pilot y+ Loop**: Run a 30–50 iteration pilot solve after mesh import to verify actual wall y+ distribution before full production runs.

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
    │   ├── udf-standards.md               # C UDF authoring, MPI safety & multiphase checks
    │   ├── physics-qa-and-postproc.md     # Multi-physics QA & convergence criteria
    │   └── convergence-diagnostics.md     # Fluent Doctor divergence & failure troubleshooting
    ├── scripts/
    │   ├── mesh_plan.py                   # Formula-backed y+ & boundary-layer planner
    │   ├── fluent_mesh_check.py           # Headless Fluent mesh import & diff gate
    │   ├── case_audit.py                  # Static Red/Yellow/Green Fluent case audit
    │   ├── doe_runner.py                  # Resumable PyFluent DOE parametric runner
    │   ├── gci_check.py                   # ASME V&V 20 Grid Convergence Index (GCI) check
    │   ├── parse_fluent_qa.py             # Transcript (.trn) & monitor (.out) QA parser
    │   ├── plot_fluent_monitors.py        # Headless residual & monitor PNG plotter
    │   ├── post_visualize.py              # Headless 3D contour & vector PNG renderer
    │   └── build_report.py                # One-command Markdown verification report builder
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

- **Antigravity (Global — all workspaces)**: copy `ansys-fluent/` to `~/.gemini/config/skills/ansys-fluent/`
- **Project / Workspace-Specific**: copy `ansys-fluent/` to `<your-project>/.agents/skills/ansys-fluent/`

### 3. Run Helper Scripts & Unit Tests

```bash
# 1) Run unit tests (Python 3.10+ standard library only)
python -m unittest discover -s ansys-fluent/tests -v

# 2) Generate a formula-backed boundary-layer plan
python ansys-fluent/scripts/mesh_plan.py \
  --rho 1.225 --mu 1.7894e-5 --vel 10.0 --length 0.5 --yplus 1.0 --growth 1.2 \
  --flow-type external_flat_plate --out mesh_plan.json

# 3) Run headless Fluent mesh import & quality gate (requires licensed Ansys Fluent)
python ansys-fluent/scripts/fluent_mesh_check.py \
  --mesh path/to/mesh.msh.h5 --dim 3ddp --nproc 2 --out mesh_check.json

# 4) Parse Fluent transcript/monitors and generate PNG plots
python ansys-fluent/scripts/parse_fluent_qa.py --trn run.trn --monitor monitors.out
python ansys-fluent/scripts/plot_fluent_monitors.py --trn run.trn --monitor monitors.out --out-dir figures

# 5) Run ASME GCI 3-grid mesh-independence verification
python ansys-fluent/scripts/gci_check.py --cells 10000 22500 50625 --phi 10.90 10.40 10.1778 --dim 2
```

---

## Curated Open-Source Ecosystem

This skill is designed to complement the official PyAnsys ecosystem and community CFD tools:

| Project | License | Stage | How It Complements This Skill |
| :--- | :--- | :--- | :--- |
| [ansys/pyfluent](https://github.com/ansys/pyfluent) | MIT | Pre / Solve / Post | Official Pythonic interface for Watertight meshing, solver setup, and DOE sweeps |
| [ansys/pyfluent-visualization](https://github.com/ansys/pyfluent-visualization) | MIT | Post-Processing | Official PyVista/Matplotlib library for headless 3D contours, vectors, streamlines, and XY plots |
| [ansys/pyfluent-mcp](https://github.com/ansys/pyfluent-mcp) | Apache-2.0 | AI Agent MCP | Official Ansys MCP server for live settings tree inspection, sandboxed execution, case diffing, and screenshots |
| [ansys/pyfluent-examples](https://github.com/ansys/pyfluent-examples) | MIT | End-to-End | Official benchmark and application examples across meshing, physics, and post-processing |
| [cavoiie/fluent-cfd-skill](https://github.com/cavoiie/fluent-cfd-skill) | MIT | AI Agent Skill | Community AI/Codex skill for Fluent and PyFluent CFD workflows |
| [llnl/paraview_mcp](https://github.com/llnl/paraview_mcp) | BSD-3-Clause | Post-Processing MCP | LLNL ParaView multimodal scientific visualization MCP server |
| [SciMate-AI/HPC-Skills](https://github.com/SciMate-AI/HPC-Skills) | MIT | CFD & HPC | Portable agent skills across OpenFOAM, SU2, ParaView, Gmsh, and MPI/SLURM |
| [Soljourner/claude-engineering-skills](https://github.com/Soljourner/claude-engineering-skills) | MIT | Engineering | Modular mechanical & aerospace engineering skills including fluid dynamics |
| [csml-rpi/AI-CFD-Scientist](https://github.com/csml-rpi/AI-CFD-Scientist) | No explicit license (reference only) | CFD Research | End-to-end agentic CFD workflow & mesh-independence gating reference |
| [swtbkim/openfoam-claude-suite](https://github.com/swtbkim/openfoam-claude-suite) | MIT | OpenFOAM Diagnostics | OpenFOAM automation skill suite & structured failure diagnosis taxonomy reference |
| [ESSS/multi-phase-checks](https://github.com/ESSS/multi-phase-checks) | No explicit license (reference only) | Multiphase UDF | Conceptual reference for Fluent's built-in multiphase status variables (no code copied) |

---

## Inspiration & Citation

- **Methodology Inspiration**: The *"Criteria -> Execution -> Verification"* governance model, formula-backed mesh planning, strict Fluent ground-truth gating, version diffing, and ANSYS license redline were inspired by **九根火柴 (WeChat Official Account, 2026-11-28)** — [*Agent跑前处理画网格 Skill，网格大佬帮我看看效果？*](https://mp.weixin.qq.com/s/vKHyf8Ctu_tiJga7GDwRxw) (conceptual inspiration only; all code in this repository is independently written).
- **References & Attributions**: Full bibliographic references (Blasius 1908, Schlichting 1979, Petukhov 1970) and license/trademark notices are documented in [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).
- **Cite This Repository**: Use GitHub's **Cite this repository** button powered by [CITATION.cff](./CITATION.cff).

---

## Compatibility & Disclaimer

- **Ansys Fluent**: Tested on Ansys Fluent 2023 R1 (v231); auto-discovers any configured `AWP_ROOT` version.
- **PyFluent**: Recommended in an isolated Python 3.10–3.12 Conda/venv environment with `ansys-fluent-core`, `numpy`, `pandas`, and `matplotlib`.
- **Disclaimer**: Independent open-source community skill, not affiliated with or endorsed by ANSYS, Inc. A valid local Ansys Fluent license is required for solver runs.

## License

Released under the [MIT License](./LICENSE).
