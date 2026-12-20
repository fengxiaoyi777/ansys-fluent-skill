# Changelog

All notable changes to this project will be documented in this file.

## [1.3.0] - 2026-12-20

### Added
- `ansys-fluent/scripts/post_visualize.py`: Headless 3D cut-plane contour and velocity vector renderer powered by `ansys-fluent-visualization` / PyVista.
- `ansys-fluent/scripts/doe_runner.py`: Resumable multi-case DOE parametric sweep runner supporting CSV/JSON operating-point tables, `--dry-run`, and `--resume`.
- `ansys-fluent/scripts/case_audit.py`: Static Red/Yellow/Green Fluent setup audit (precision, discretization order, extreme URF, boundary pairing, turbulence model, fatal log errors).
- `ansys-fluent/scripts/build_report.py`: Automated Markdown CFD verification report assembler combining mesh plan, mesh gate, static audit, GCI, and diagnostic figures.
- Unit tests covering all 9 helper scripts (`10` unit tests total).

## [1.2.0] - 2026-12-20

### Added
- `ansys-fluent/scripts/gci_check.py`: ASME V&V 20 / Celik et al. (2008) 3-grid Grid Convergence Index (GCI) mesh-independence calculator with unit tests.
- `ansys-fluent/references/convergence-diagnostics.md`: Structured Fluent Doctor divergence & failure troubleshooting matrix (F1–F8).
- Expanded curated GitHub CFD skill & MCP ecosystem (`llnl/paraview_mcp`, `SciMate-AI/HPC-Skills`, `Soljourner/claude-engineering-skills`, `csml-rpi/AI-CFD-Scientist`, `swtbkim/openfoam-claude-suite`) with full SPDX license and bibliographic attributions.

## [1.1.0] - 2026-12-20

### Added
- `ansys-fluent/references/postprocessing-visualization.md`: Complete post-processing playbook covering `pyfluent-visualization` (PyVista/Matplotlib), native TUI CGNS/CSV/PNG exports, and official `ansys/pyfluent-mcp` integration.
- `ansys-fluent/scripts/plot_fluent_monitors.py`: Headless Matplotlib (`Agg`) plotter for Fluent `monitors.out` and `.trn` residual histories.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) testing Python 3.10, 3.11, and 3.12.
- `CONTRIBUTING.md`, `CHANGELOG.md`, and curated open-source ecosystem attribution tables in both `README.md` and `README_CN.md`.
- Unit tests for residual and monitor parsing in `test_fluent_skill.py`.

## [1.0.0] - 2026-12-20

### Added
- Initial public release of the `ansys-fluent` AI Agent Skill with bilingual homepages (`README.md` / `README_CN.md`), MIT License, modular engineering playbooks, `mesh_plan.py`, `fluent_mesh_check.py`, `parse_fluent_qa.py`, and unit tests.
