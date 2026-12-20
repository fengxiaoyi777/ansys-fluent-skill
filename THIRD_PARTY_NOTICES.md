# Third-Party Notices, Ecosystem Attributions & Technical References

All source code, scripts, unit tests, and documentation in this repository are original works licensed under the [MIT License](./LICENSE). **No third-party source code is copied or redistributed in this repository.** External projects are referenced strictly via their public URLs and documented APIs.

---

## 1. Referenced Open-Source Projects

| Project | Maintainer | License (SPDX) | Relationship |
| :--- | :--- | :--- | :--- |
| [ansys/pyfluent](https://github.com/ansys/pyfluent) | ANSYS, Inc. | `MIT` | Optional runtime dependency (`ansys-fluent-core`); referenced via public Python API |
| [ansys/pyfluent-visualization](https://github.com/ansys/pyfluent-visualization) | ANSYS, Inc. | `MIT` | Optional post-processing dependency (`ansys-fluent-visualization`); referenced via public Python API |
| [ansys/pyfluent-mcp](https://github.com/ansys/pyfluent-mcp) | ANSYS, Inc. | `Apache-2.0` | Optional companion MCP server (`ansys-fluent-mcp`); referenced for live session integration |
| [ansys/pyfluent-examples](https://github.com/ansys/pyfluent-examples) | ANSYS, Inc. | `MIT` | External reference examples |
| [cavoiie/fluent-cfd-skill](https://github.com/cavoiie/fluent-cfd-skill) | cavoiie | `MIT` | Community reference project (no code copied) |
| [llnl/paraview_mcp](https://github.com/llnl/paraview_mcp) | Lawrence Livermore National Laboratory | `BSD-3-Clause` | Optional ParaView multimodal MCP server reference |
| [SciMate-AI/HPC-Skills](https://github.com/SciMate-AI/HPC-Skills) | SciMate-AI | `MIT` | Broader CFD/HPC ecosystem reference (no code copied) |
| [Soljourner/claude-engineering-skills](https://github.com/Soljourner/claude-engineering-skills) | Soljourner | `MIT` | Broader engineering skill ecosystem reference (no code copied) |
| [csml-rpi/AI-CFD-Scientist](https://github.com/csml-rpi/AI-CFD-Scientist) | csml-rpi | No explicit license | Conceptual reference for mesh-independence gating (no code copied) |
| [swtbkim/openfoam-claude-suite](https://github.com/swtbkim/openfoam-claude-suite) | swtbkim | `MIT` | Conceptual reference for CFD failure diagnosis taxonomy (no code copied) |
| [ESSS/multi-phase-checks](https://github.com/ESSS/multi-phase-checks) | ESSS | No explicit license | Conceptual reference only for Fluent's built-in `sg_mphase.h` variables (no code copied) |

---

## 2. Technical & Bibliographic References (Empirical Correlations & Manuals)

The empirical boundary-layer correlations in `ansys-fluent/scripts/mesh_plan.py` and engineering QA criteria in `ansys-fluent/references/` follow standard fluid mechanics literature and vendor documentation:

1. **Blasius, H. (1908).** "Grenzschichten in Flüssigkeiten mit kleiner Reibung." *Zeitschrift für Mathematik und Physik*, 56, 1–37. (Laminar flat-plate skin friction `Cf = 0.664 / sqrt(Re_L)` and boundary-layer thickness `delta = 4.91 * L / sqrt(Re_L)`.)
2. **Schlichting, H. (1979).** *Boundary-Layer Theory* (7th ed.). McGraw-Hill, New York. (Turbulent flat-plate skin friction `Cf = (2 * log10(Re_L) - 0.65)^-2.3` and 1/7-power-law thickness `delta = 0.37 * L * Re_L^-0.2`.)
3. **Petukhov, B. S. (1970).** "Heat Transfer and Friction in Turbulent Pipe Flow with Variable Physical Properties." *Advances in Heat Transfer*, Vol. 6, pp. 503–564. Academic Press. (Smooth-pipe turbulent Darcy friction factor `f = (0.790 * ln(Re_D) - 1.64)^-2`, `Cf = f / 4`.)
4. **Roache, P. J. (1994).** "Perspective: A Method for Uniform Reporting of Grid Refinement Studies." *ASME Journal of Fluids Engineering*, 116(3), 405–413. (Grid Convergence Index formulation in `gci_check.py`.)
5. **Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., & Raad, P. E. (2008).** "Procedure for Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications." *ASME Journal of Fluids Engineering*, 130(7), 078001. (ASME V&V 20 3-grid apparent order and GCI procedure in `gci_check.py`.)
6. **ANSYS, Inc.** *Ansys Fluent User's Guide* and *Ansys Fluent Customization Manual*. (Mesh quality definitions, TUI batch options, parallel UDF macros, and `sg_mphase.h` solver variables.)

---

## 3. Methodology Inspiration & Acknowledgments

The three-stage CFD automation governance model ("Criteria -> Execution -> Verification"), formula-backed planning with explicit assumptions, strict Fluent ground-truth quality gating (no threshold tampering), version-to-version quality diffing, and the ANSYS license redline were inspired by the engineering methodology shared in:

- **九根火柴 (WeChat Official Account), 2026-11-28.** *《Agent跑前处理画网格 Skill，网格大佬帮我看看效果？》* — [Original Article](https://mp.weixin.qq.com/s/vKHyf8Ctu_tiJga7GDwRxw). *(Conceptual & methodological inspiration only; no source code was published or copied—all scripts and playbooks in this repository are independent original implementations.)*

---

## 4. Trademark Notice

ANSYS, Ansys Fluent, Ansys Workbench, and PyAnsys are trademarks or registered trademarks of ANSYS, Inc. or its subsidiaries. This project is an independent community effort and is not affiliated with or endorsed by ANSYS, Inc.
