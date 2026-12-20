# Ansys Fluent AI Agent Skill (`ansys-fluent`)

[English](./README.md) | **简体中文**

[![CI](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Ansys Fluent](https://img.shields.io/badge/Ansys%20Fluent-2023%20R1%2B-orange.svg)](#兼容性与免责声明)
[![Python](https://img.shields.io/badge/Python-3.10--3.12-green.svg)](#快速安装与使用)

> 面向 **Ansys Fluent** 的工程级 AI Agent Skill，围绕 **“判据 → 执行 → 验收”** 三段式流程，打通前处理网格规划、无头批处理求解、C 语言 UDF 安全开发与自动化后处理验收。

---

## 核心能力一览

| 阶段 | 核心能力 | 工程规范与保障 | 对应文件 |
| :--- | :--- | :--- | :--- |
| **前处理规划** | 按雷诺数与流动类型自动计算边界层首层高度 y1、总厚与建议层数 | 每个参数附带公式出处与显式假设，y+ 落入缓冲层（5–30）自动预警 | [mesh_plan.py](./ansys-fluent/scripts/mesh_plan.py) |
| **网格质量门禁** | 自动探测本机 Fluent，无头执行网格导入与质量检查，支持多版本差值对比 | 刚性门禁：负体积 = 0、最小正交质量 >= 0.10、最大偏斜度 <= 0.90，不达标直接报失败 | [fluent_mesh_check.py](./ansys-fluent/scripts/fluent_mesh_check.py) |
| **自动化求解与 DOE** | PyFluent 多工况参数扫描、Watertight 一体化、TUI 无头批处理与 Case 静态体检 | 断点续跑、红/黄/绿体检表、禁用弹窗防卡死、ANSYS 许可证红线（失败最多重试 1 次） | [doe_runner.py](./ansys-fluent/scripts/doe_runner.py) / [case_audit.py](./ansys-fluent/scripts/case_audit.py) |
| **C 语言 UDF** | 常用宏选型、MPI 并行安全检查、Windows 内置 Clang 编译与挂钩 | 强制校验并行隔离与全局归约，内置多相流模型与相数前置防呆自检 | [udf-standards.md](./ansys-fluent/references/udf-standards.md) |
| **后处理与验收报告** | 3D 截面云图/矢量自动出图、日志诊断、无头收敛绘图、ASME GCI 验证与一键报告汇总 | 残差 + 监测平稳 + 守恒性三要素联合验收，一键输出完整 Markdown 工程验收报告 | [post_visualize.py](./ansys-fluent/scripts/post_visualize.py) / [build_report.py](./ansys-fluent/scripts/build_report.py) / [gci_check.py](./ansys-fluent/scripts/gci_check.py) |

### 覆盖的物理场与前处理策略

- **双引擎前处理**：3D 复杂几何、3D 边界层与共轭传热优先使用 PyFluent Watertight Geometry（Poly-Hexcore + 棱柱边界层 + 共享拓扑）；2D / 2.5D 规则算例兼容 Gmsh，最终统一以 Fluent 实测质量为准。
- **全物理场审查清单**：覆盖常规内/外流、共轭传热与辐射（CHT / S2S / DO）、多相流/组分/燃烧（VOF / DPM / Eulerian），以及旋转机械与动网格（MRF / Sliding Mesh / Dynamic Mesh）。
- **真实 y+ 闭环**：网格导入合格后建议先跑 30–50 步快速试算，回读真实壁面 y+ 分布再决定是否迭代加密。

---

## 目录结构

```text
ansys-fluent-skill/
├── README.md                              # 英文主页
├── README_CN.md                           # 中文主页（当前页）
├── CITATION.cff                           # GitHub 标准引用元数据
├── THIRD_PARTY_NOTICES.md                 # 第三方声明与公式文献出处
├── CONTRIBUTING.md                        # 贡献指南
├── CHANGELOG.md                           # 版本变更日志
├── LICENSE                                # MIT 开源协议
├── .github/workflows/ci.yml               # GitHub Actions 自动单测 CI
└── ansys-fluent/                          # 可直接安装到 AI Agent 的 Skill 目录
    ├── SKILL.md                           # 主入口与调度规范
    ├── references/
    │   ├── meshing-and-gating.md          # 双引擎前处理、y+ 规划与网格门禁
    │   ├── pyfluent-automation.md         # PyFluent 脚本与参数化扫描指南
    │   ├── postprocessing-visualization.md # 3D/2D 后处理可视化与 pyfluent-mcp 协同
    │   ├── tui-journal-batch.md           # TUI .jou 无头批处理指南
    │   ├── udf-standards.md               # C 语言 UDF、MPI 并行安全与多相流校验
    │   ├── physics-qa-and-postproc.md     # 多物理场建模 QA 与收敛验收
    │   └── convergence-diagnostics.md     # Fluent Doctor 发散与常见故障诊断矩阵
    ├── scripts/
    │   ├── mesh_plan.py                   # 边界层与网格公式规划脚本
    │   ├── fluent_mesh_check.py           # Fluent 无头导入验收与版本对比
    │   ├── case_audit.py                  # Fluent Case 红/黄/绿静态体检脚本
    │   ├── doe_runner.py                  # 多工况 DOE 参数扫描与断点续跑
    │   ├── gci_check.py                   # ASME GCI 三网格无关性验证脚本
    │   ├── parse_fluent_qa.py             # 转录日志与监测文件 QA 解析
    │   ├── plot_fluent_monitors.py        # 残差与物理量监测无头绘图脚本
    │   ├── post_visualize.py              # PyVista 无头 3D 截面云图与矢量出图
    │   └── build_report.py                # 一键汇总生成 Markdown 工程验收报告
    └── tests/
        └── test_fluent_skill.py           # 单元测试
```

---

## 快速安装与使用

### 1. 下载仓库

```bash
git clone https://github.com/fengxiaoyi777/ansys-fluent-skill.git
```

也可以直接点击 GitHub 页面右上角的 **Code → Download ZIP** 下载压缩包。

### 2. 安装到 AI Agent（如 Antigravity）

- **全局生效（推荐）**：将 `ansys-fluent/` 文件夹复制到 `~/.gemini/config/skills/ansys-fluent/`
- **仅当前项目生效**：将 `ansys-fluent/` 文件夹复制到 `<项目根目录>/.agents/skills/ansys-fluent/`

### 3. 运行内置工具脚本

```bash
# 1) 运行单元测试（仅依赖 Python 3.10+ 标准库）
python -m unittest discover -s ansys-fluent/tests -v

# 2) 生成带公式出处的边界层与网格规划
python ansys-fluent/scripts/mesh_plan.py \
  --rho 1.225 --mu 1.7894e-5 --vel 10.0 --length 0.5 --yplus 1.0 --growth 1.2 \
  --flow-type external_flat_plate --out mesh_plan.json

# 3) 调用本机 Fluent 无头执行网格导入验收（需合法本地授权）
python ansys-fluent/scripts/fluent_mesh_check.py \
  --mesh path/to/mesh.msh.h5 --dim 3ddp --nproc 2 --out mesh_check.json

# 4) 解析日志与监测文件并自动出图
python ansys-fluent/scripts/parse_fluent_qa.py --trn run.trn --monitor monitors.out
python ansys-fluent/scripts/plot_fluent_monitors.py --trn run.trn --monitor monitors.out --out-dir figures

# 5) 三套网格 ASME GCI 网格无关性验证
python ansys-fluent/scripts/gci_check.py --cells 10000 22500 50625 --phi 10.90 10.40 10.1778 --dim 2
```

---

## 精选 GitHub 开源生态

本 Skill 严格遵循开源协议规范，建议与以下官方及社区项目协同使用：

| 项目 | 协议 | 适用阶段 | 协同方式 |
| :--- | :--- | :--- | :--- |
| [ansys/pyfluent](https://github.com/ansys/pyfluent) | MIT | 前处理 / 求解 / 后处理 | Ansys 官方 Python 接口，支持 Watertight 网格、求解与参数化扫描 |
| [ansys/pyfluent-visualization](https://github.com/ansys/pyfluent-visualization) | MIT | 后处理可视化 | Ansys 官方 PyVista / Matplotlib 库，支持无头 3D 云图、速度矢量与 XY 曲线 |
| [ansys/pyfluent-mcp](https://github.com/ansys/pyfluent-mcp) | Apache-2.0 | AI Agent MCP | Ansys 官方开源 MCP 服务器，支持实时设置树探查、沙箱执行、Case 对比与截屏 |
| [ansys/pyfluent-examples](https://github.com/ansys/pyfluent-examples) | MIT | 全流程示例 | Ansys 官方前处理、求解与后处理端到端应用示例库 |
| [cavoiie/fluent-cfd-skill](https://github.com/cavoiie/fluent-cfd-skill) | MIT | AI Agent Skill | 社区高星 Fluent / PyFluent CFD 工作流 Skill |
| [llnl/paraview_mcp](https://github.com/llnl/paraview_mcp) | BSD-3-Clause | 后处理 MCP | 劳伦斯利弗莫尔国家实验室 ParaView 多模态可视化 MCP |
| [SciMate-AI/HPC-Skills](https://github.com/SciMate-AI/HPC-Skills) | MIT | 通用 CFD / HPC | 涵盖 OpenFOAM、SU2、ParaView、Gmsh 与 MPI/SLURM 的跨求解器 Skill 集合 |
| [Soljourner/claude-engineering-skills](https://github.com/Soljourner/claude-engineering-skills) | MIT | 机械/航空工程 | 覆盖流体力学、湍流模型与机械工程的模块化 Skill 集合 |
| [csml-rpi/AI-CFD-Scientist](https://github.com/csml-rpi/AI-CFD-Scientist) | 无显式协议（仅参考） | CFD 研究流水线 | 端到端智能 CFD 研究流程与网格无关性验证思路参考 |
| [swtbkim/openfoam-claude-suite](https://github.com/swtbkim/openfoam-claude-suite) | MIT | OpenFOAM 诊断 | OpenFOAM 自动化 Skill 套件与结构化故障诊断（of-doctor）思路参考 |
| [ESSS/multi-phase-checks](https://github.com/ESSS/multi-phase-checks) | 无显式协议（仅参考） | 多相流 UDF | 参考其对 Fluent 内置多相流状态变量的用法说明（未复制源码） |

---

## 设计灵感与引用说明

- **方法论致谢**：本仓库的“判据 → 执行 → 验收”三段式治理框架、公式出处化规划、以 Fluent 实测为准的刚性门禁、版本差值对比及 ANSYS 许可证红线，受公众号 **「九根火柴」（2026-11-28）** 文章 [《Agent跑前处理画网格 Skill，网格大佬帮我看看效果？》](https://mp.weixin.qq.com/s/vKHyf8Ctu_tiJga7GDwRxw) 启发（原文未公开源码，本仓库全部脚本与文档均为独立原创实现）。
- **文献与合规声明**：流体力学经验公式文献出处（Blasius 1908、Schlichting 1979、Petukhov 1970）及完整第三方协议、商标声明详见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。
- **学术引用**：点击 GitHub 右侧 **Cite this repository** 即可导出标准 BibTeX / APA 引用（基于 [CITATION.cff](./CITATION.cff)）。

---

## 兼容性与免责声明

- **Ansys Fluent**：已在 Ansys Fluent 2023 R1（v231）实测通过，脚本自动识别本机任意已配置的 `AWP_ROOT` 版本。
- **PyFluent 环境**：建议在独立 Python 3.10–3.12 Conda / 虚拟环境中安装 `ansys-fluent-core`、`numpy`、`pandas`、`matplotlib`。
- **免责声明**：本项目为独立开源社区 Skill，与 ANSYS, Inc. 无官方隶属关系；执行求解需本机具备合法授权的 Ansys Fluent。

## 开源协议

基于 [MIT License](./LICENSE) 开源，欢迎 Star、Fork 与提交 Pull Request！
