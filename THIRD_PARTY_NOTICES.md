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
| [ESSS/multi-phase-checks](https://github.com/ESSS/multi-phase-checks) | ESSS | No explicit license | Conceptual reference only for Fluent's built-in `sg_mphase.h` variables (no code copied) |

---

## 2. Technical & Bibliographic References (Empirical Correlations & Manuals)

The empirical boundary-layer correlations in `ansys-fluent/scripts/mesh_plan.py` and engineering QA criteria in `ansys-fluent/references/` follow standard fluid mechanics literature and vendor documentation:

1. **Blasius, H. (1908).** "Grenzschichten in Flüssigkeiten mit kleiner Reibung." *Zeitschrift für Mathematik und Physik*, 56, 1–37. (Laminar flat-plate skin friction $C_f = 0.664 / \sqrt{Re_L}$ and boundary-layer thickness $\delta = 4.91 L / \sqrt{Re_L}$.)
2. **Schlichting, H. (1979).** *Boundary-Layer Theory* (7th ed.). McGraw-Hill, New York. (Turbulent flat-plate skin friction $C_f = (2 \log_{10} Re_L - 0.65)^{-2.3}$ and 1/7-power-law thickness $\delta = 0.37 L Re_L^{-0.2}$.)
3. **Petukhov, B. S. (1970).** "Heat Transfer and Friction in Turbulent Pipe Flow with Variable Physical Properties." *Advances in Heat Transfer*, Vol. 6, pp. 503–564. Academic Press. (Smooth-pipe turbulent Darcy friction factor $f = (0.790 \ln Re_D - 1.64)^{-2}$, $C_f = f / 4$.)
4. **ANSYS, Inc.** *Ansys Fluent User's Guide* and *Ansys Fluent Customization Manual*. (Mesh quality definitions, TUI batch options, parallel UDF macros, and `sg_mphase.h` solver variables.)

---

## 3. Trademark Notice

ANSYS, Ansys Fluent, Ansys Workbench, and PyAnsys are trademarks or registered trademarks of ANSYS, Inc. or its subsidiaries. This project is an independent community effort and is not affiliated with or endorsed by ANSYS, Inc.
