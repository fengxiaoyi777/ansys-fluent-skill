# Contributing to `ansys-fluent-skill` / 贡献指南

Thank you for your interest in contributing! / 感谢你参与共建！

## Guidelines / 贡献规范

1. **No Personal Paths or Secrets / 严禁包含个人路径或敏感信息**
   - Never commit local usernames, license server hostnames, API keys, or proprietary CAD/mesh files.
   - Use `AWP_ROOT*` environment variables or relative paths in all scripts and docs.
2. **Respect Open-Source Licenses / 尊重开源协议与署名**
   - Do not copy third-party code without compatible licensing and clear attribution.
   - Prefer linking official APIs (e.g., PyAnsys / PyFluent) and writing original, testable playbooks and utilities.
3. **Keep Helper Scripts Tested / 保持脚本可测**
   - Run `python -m unittest discover -s ansys-fluent/tests -v` before opening a Pull Request.
   - New scripts under `ansys-fluent/scripts/` should include unit tests in `ansys-fluent/tests/`.
4. **Engineering Rigor / 工程严谨性**
   - Never relax quality or convergence gates to mask failing meshes or diverged solves.
   - Cite empirical formulas and assumptions explicitly.
