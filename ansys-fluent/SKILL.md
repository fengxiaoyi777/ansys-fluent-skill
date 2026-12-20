---
name: ansys-fluent
description: >-
  Specialized Ansys Fluent CFD automation, scripting, UDF authoring, and
  engineering QA workflow. Use when the user asks to write or debug PyFluent
  (ansys-fluent-core) scripts, TUI journal (.jou) batch files, C UDFs, run
  headless Fluent solves, set up parametric sweeps, or audit CFD mesh quality,
  physics models (internal/external flow, CHT/heat transfer, multiphase/species/
  combustion, MRF/sliding/dynamic mesh), convergence, and post-processing reports.
---

# Ansys Fluent 自动化与工程规范指南 (`ansys-fluent`)

本 Skill 用于规范和加速 **Ansys Fluent** 的全流程 CFD 自动化工作（PyFluent、TUI Journal 批处理、C UDF 开发、前处理/求解/后处理工程审查）。

## 1. 环境探测与工具路由

本 Skill 兼容 **Ansys Fluent 2023 R1 (`v231`) 及以上版本**（脚本自动通过 `AWP_ROOT*` 环境变量发现本机 Fluent 安装路径，无需硬编码路径）：

- **Ansys Fluent**: 自动探测 `%AWP_ROOT<ver>%\fluent\ntbin\win64\fluent.exe`（或 Linux PATH 中的 `fluent`）
- **Ansys Workbench**: `%AWP_ROOT<ver>%\Framework\bin\Win64\RunWB2.exe`
- **PyFluent (`ansys-fluent-core`)**: 建议在独立 Python 3.10–3.12 Conda/venv 环境中安装 `ansys-fluent-core`。

### 求解器调用原则（严格遵守）

1. **真实求解原则**：严禁伪造残差、压降、传热系数、质量流量或收敛结论；所有数值结果必须来自真实 Fluent 求解输出（transcript / report-file / `.out`）。
2. **优先使用 MCP 调度无头 Fluent**：
   - 环境/许可证检查：调用 `cad_cad` 的 `cae_solvers_entitlement_audit`。
   - 运行 TUI Journal / 批处理求解：调用 `ansys_mechanical_or_fluent_run(solver="fluent", run_on="windows", input_path=..., script_or_journal=..., nproc=..., analysis_type="cfd_steady"|"cfd_transient")`。
   - **长时计算（> 60 秒）**：必须传 `async_mode=True`，拿到 `job_id` 后通过 `action="status"` 查询进度，或用 `action="cancel"` 安全终止。
3. **运行模式选择**：
   - **PyFluent**（推荐用于参数化扫描、DOE、Watertight 网格+求解一体化、与 NumPy/Pandas/Matplotlib 联动）。
   - **TUI Journal (`.jou`)**（推荐用于无 Python 依赖的稳定批处理、集群/本机无头复现、与 `ansys_mechanical_or_fluent_run` 直接集成）。
   - **Workbench Journal (`.wbjn`)**（仅在需要跨 CAD/Mechanical 耦合或现有 `.wbpj` 项目时使用）。

## 2. 按需加载专项参考手册（Progressive Disclosure）

根据任务类型，**只读取当前任务所需的参考文件**：

| 任务类型 | 参考文档 |
| :--- | :--- |
| 前处理双引擎（PyFluent Watertight + Gmsh）、`y+` 公式规划、导入门禁与版本对比 | [meshing-and-gating.md](./references/meshing-and-gating.md) |
| PyFluent 脚本、Watertight Meshing、参数化扫描、Python 后处理 | [pyfluent-automation.md](./references/pyfluent-automation.md) |
| TUI Journal (`.jou`) 编写、无头防卡死设置、批处理求解与日志解析 | [tui-journal-batch.md](./references/tui-journal-batch.md) |
| C UDF 编写、并行 MPI 安全检查、多相流校验与 Windows 编译挂钩 | [udf-standards.md](./references/udf-standards.md) |
| 网格/物理模型/收敛性审查（内流外流、CHT传热、多相流/燃烧、旋转/动网格）与自动化报告 | [physics-qa-and-postproc.md](./references/physics-qa-and-postproc.md) |
| 后处理 3D/2D 可视化（PyFluent-Visualization）、自动出图、CGNS 导出与 `pyfluent-mcp` 协同 | [postprocessing-visualization.md](./references/postprocessing-visualization.md) |
| 求解发散与常见故障诊断（Fluent Doctor：浮升力/连续性/回流/VOF/动网格/UDF 排错）与 GCI 网格无关性 | [convergence-diagnostics.md](./references/convergence-diagnostics.md) |

## 3. 标准 CFD 自动化执行流程

1. **明确输入与公式规划（判据先行）**：
   - 确认几何/网格格式（`.msh`/`.msh.h5`/`.cas.h5`/`.step`）、维度（`3ddp`）、稳态/瞬态及关键工程输出量（`ΔP`、`Tmax`、`h`、`Cd`、扭矩等）。
   - 需要边界层估算时，先运行 [mesh_plan.py](./scripts/mesh_plan.py) 生成带公式出处和显式假设的 `mesh_plan.json`。
2. **前置网格与物理审查（Pre-Solve Gate）**：
   - 运行 [fluent_mesh_check.py](./scripts/fluent_mesh_check.py) 通过本机 Fluent R23 做无头导入校验（支持 `--compare` 输出版本差值）：负体积 = 0、最小正交质量 >= 0.10、最大偏斜度 <= 0.90。**以 Fluent 实测读数为最终裁决，不达标如实报失败，严禁调阈值掩盖。**
   - **ANSYS 许可证红线**：许可启动报错最多重试 1 次，失败则原样贴出报错并停止，严禁改动本机 ANSYS 安装或 FlexLM 配置。
   - 检查对应物理场景推荐设置、多域拓扑（CHT `Coupled Wall` / 旋转机械 `Interface`）与监测器定义（见 `physics-qa-and-postproc.md`）。
3. **无头安全执行**：
   - 禁用交互弹窗（TUI 使用 `/file/set-batch-options no yes no`，避免因文件已存在而卡死）。
   - 开启自动保存（autosave）与双精度（`3ddp`），记录完整 transcript 日志。
4. **后处理与守恒性验收（Post-Solve Gate）**：
   - 验收三要素：**残差下降** + **关键物理量监测平稳** + **全局质量/能量/组分守恒**（质量不平衡 < 0.1%，能量不平衡 < 1%）。
   - 可运行内置解析与绘图脚本快速生成 QA 摘要与曲线图：
     - `python scripts/parse_fluent_qa.py --trn run_transcript.trn --monitor monitors.out`（[parse_fluent_qa.py](./scripts/parse_fluent_qa.py)）
     - `python scripts/plot_fluent_monitors.py --trn run_transcript.trn --monitor monitors.out --out-dir report_figures`（[plot_fluent_monitors.py](./scripts/plot_fluent_monitors.py)）
   - 汇总结果并生成结构化对比表或曲线图，保留可复现的脚本、日志与 `.cas.h5`/`.dat.h5` 路径。
