# Changelog

All notable changes to this project will be documented in this file.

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
