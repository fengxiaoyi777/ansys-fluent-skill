# Ansys Fluent AI Agent 自动化与规范化 Skill (`ansys-fluent`)

[English](./README.md) | **简体中文**

[![CI](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/fengxiaoyi777/ansys-fluent-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Ansys Fluent](https://img.shields.io/badge/Ansys%20Fluent-2023%20R1%2B-orange.svg)](#兼容性与说明)
[![Python](https://img.shields.io/badge/Python-3.10%20--%203.12-green.svg)](#快速安装与使用)

面向 **Ansys Fluent** 的工程级 AI Agent Skill，覆盖 **PyFluent Python 自动化、TUI Journal 无头批处理、C UDF 编写与并行安全审查、前处理网格门禁及多物理场收敛验收**。

整体围绕 **“判据 → 执行 → 验收”** 三段式工程治理理念构建：不只让 AI 快速生成脚本，更通过可执行的公式规划、Fluent 实测门禁与日志守恒性检查，确保每一步产出可追溯、可验收。

---

## 核心特性

- **公式可追溯的边界层与网格规划（`scripts/mesh_plan.py`）**
  - 按雷诺数与流动类型（外流平板 Schlichting / 内流管道 Petukhov）自动计算壁面摩阻系数 `Cf`、摩擦速度 `uτ`、首层网格高度 `y1`、边界层厚度与建议棱柱层数；输出带**公式出处**与**显式工程假设**的 `mesh_plan.json`，并在 `y+` 落入缓冲层（5–30）时自动预警。
- **版本无关的 Fluent 无头网格验收与版本对比（`scripts/fluent_mesh_check.py`）**
  - 自动通过 `AWP_ROOT*` 环境变量探测本机 Fluent，无头执行 `/mesh/check` 和 `/mesh/quality`。
  - 刚性门禁：`负体积 = 0`、`Min Orthogonal Quality >= 0.10`、`Max Skewness <= 0.90`；**以 Fluent 实测读数为最终裁决，不达标直接报失败，严禁调低阈值掩盖**。
  - 内置 **ANSYS 许可证红线**（许可报错最多重试 1 次，绝不修改本机 ANSYS 安装或 FlexLM 配置），支持 `--compare` 输出 `v1 → v2` 网格质量差值。
- **日志与监测器 QA 解析 + 无头自动出图（`scripts/parse_fluent_qa.py`、`scripts/plot_fluent_monitors.py`）**
  - 自动扫描 `.trn` 日志中的发散、浮点异常、出口回流、湍流黏度受限及质量/热量通量净值，统计 `monitors.out` 尾部波动率，并通过 Matplotlib 无头后端自动生成高分辨率残差与监测历程 PNG 图。
- **模块化工程参考手册（`references/`，按需分层加载）**
  - **双引擎前处理与验收**：3D 复杂几何/边界层/CHT 优先 **PyFluent Watertight Geometry**（Poly-Hexcore + 棱柱边界层 + 共享拓扑），2D/2.5D 规则几何支持 Gmsh；含多域拓扑检查与 **Fast Pilot `y+` 试算闭环**。
  - **PyFluent 自动化**：`try/finally` 安全退出防占许可、Watertight 一体化与断点续跑 DOE 参数化扫描。
  - **后处理与 3D/2D 可视化**：集成 `pyfluent-visualization` 无头 3D 云图/矢量/XY 曲线、CGNS/CSV 导出给 ParaView，以及与 Ansys 官方 `ansys/pyfluent-mcp` 的协同配置。
  - **TUI Journal 批处理**：`/file/set-batch-options no yes no` 无头防卡死规范、自动保存与稳态/瞬态模板。
  - **C 语言 UDF 工程规范**：常用宏选型、MPI 并行安全检查（`#if !RP_HOST`、`begin_c_loop_int`、`PRF_GRSUM1`）、多相流 `sg_mphase` / `mp_n` 前置防呆校验与 Windows 内置 Clang 编译。
  - **全物理场 QA 清单**：常规内/外流、传热与共轭传热（CHT/辐射）、多相流/组分/燃烧、旋转机械与动网格（MRF/Sliding/Dynamic Mesh）。

---

## 目录结构

```text
ansys-fluent-skill/
├── README.md                              # 英文主页
├── README_CN.md                           # 中文主页（当前页）
├── CITATION.cff                           # GitHub 标准学术引用元数据
├── THIRD_PARTY_NOTICES.md                 # 第三方开源声明与公式文献出处
├── CONTRIBUTING.md                        # 贡献指南
├── CHANGELOG.md                           # 版本变更日志
├── LICENSE                                # MIT 开源协议
├── .github/workflows/ci.yml               # GitHub Actions 自动单测 CI
└── ansys-fluent/                          # 可直接放入 Agent 的 Skill 目录
    ├── SKILL.md                           # 主入口与调度规范
    ├── references/
    │   ├── meshing-and-gating.md          # 双引擎前处理、y+ 规划与网格门禁
    │   ├── pyfluent-automation.md         # PyFluent 脚本与参数化扫描指南
    │   ├── postprocessing-visualization.md # PyFluent-Visualization、CGNS 导出与 pyfluent-mcp
    │   ├── tui-journal-batch.md           # TUI .jou 无头批处理指南
    │   ├── udf-standards.md               # C UDF、MPI 并行安全与多相流校验
    │   └── physics-qa-and-postproc.md     # 多物理场建模 QA 与收敛验收
    ├── scripts/
    │   ├── mesh_plan.py                   # 边界层/网格公式规划脚本
    │   ├── fluent_mesh_check.py           # Fluent 无头导入验收与版本对比
    │   ├── parse_fluent_qa.py             # .trn 日志与 monitors.out 解析
    │   └── plot_fluent_monitors.py        # 残差与物理量监测无头绘图脚本
    └── tests/
        └── test_fluent_skill.py           # 单元测试
```

---

## 快速安装与使用

### 1. 下载或克隆仓库

```bash
git clone https://github.com/fengxiaoyi777/ansys-fluent-skill.git
```

或者直接在 GitHub 页面点击 **Code → Download ZIP** 下载压缩包。

### 2. 安装到 AI Agent（如 Antigravity）

- **全局生效（推荐，所有项目可用）**：
  将本仓库中的 `ansys-fluent/` 文件夹复制到 `~/.gemini/config/skills/ansys-fluent/`。
- **仅当前项目生效**：
  将 `ansys-fluent/` 文件夹复制到 `<你的项目根目录>/.agents/skills/ansys-fluent/`。

### 3. 直接运行配套工具脚本与单测

```bash
# 运行全部单元测试（仅需 Python 3.10+ 标准库）
python -m unittest discover -s ansys-fluent/tests -v

# 生成带公式出处的边界层与网格规划
python ansys-fluent/scripts/mesh_plan.py \
  --rho 1.225 --mu 1.7894e-5 --vel 10.0 --length 0.5 --yplus 1.0 --growth 1.2 \
  --flow-type external_flat_plate --out mesh_plan.json

# 调用本机 Fluent 无头导入并执行网格质量门禁（需本机已授权 Ansys Fluent）
python ansys-fluent/scripts/fluent_mesh_check.py \
  --mesh path/to/mesh.msh.h5 --dim 3ddp --nproc 2 --out mesh_check.json

# 解析 Fluent 转录日志与物理量监测文件
python ansys-fluent/scripts/parse_fluent_qa.py \
  --trn run_transcript.trn --monitor monitors.out
```

---

## 精选 GitHub 开源生态与致谢

本 Skill 严格遵循开源协议规范，建议与以下 GitHub 优质官方及社区项目协同使用：

| 项目 | 协议 | 适用阶段 | 核心作用与协同方式 |
| :--- | :--- | :--- | :--- |
| [ansys/pyfluent](https://github.com/ansys/pyfluent) | MIT | 前处理 / 求解 / 后处理 | Ansys 官方 Python 接口（`ansys-fluent-core`），支持 Watertight 网格、求解与参数化扫描 |
| [ansys/pyfluent-visualization](https://github.com/ansys/pyfluent-visualization) | MIT | 后处理可视化 | Ansys 官方 PyVista/Matplotlib 后处理库，支持无头 3D 云图、速度矢量、流线与 XY 曲线 |
| [ansys/pyfluent-mcp](https://github.com/ansys/pyfluent-mcp) | Apache-2.0 | AI Agent MCP | Ansys 官方开源 PyFluent MCP 服务器，支持实时设置树探查、沙箱执行、Case 对比与截屏 |
| [ansys/pyfluent-examples](https://github.com/ansys/pyfluent-examples) | MIT | 全流程示例 | Ansys 官方前处理、求解与后处理端到端应用示例库 |
| [cavoiie/fluent-cfd-skill](https://github.com/cavoiie/fluent-cfd-skill) | MIT | AI Agent Skill | 社区高星 Fluent / PyFluent CFD 工作流 Skill，适合对照参考 |
| [ESSS/multi-phase-checks](https://github.com/ESSS/multi-phase-checks) | 无显式协议（仅思路参考） | 多相流 UDF | 仅参考其对 Fluent 内置 `sg_mphase.h` 变量（`sg_mphase` / `mp_n`）的用法说明（未复制任何源码） |

### 设计灵感与方法论致谢

- **公众号「九根火柴」（2026-11-28）** — [《Agent跑前处理画网格 Skill，网格大佬帮我看看效果？》](https://mp.weixin.qq.com/s/vKHyf8Ctu_tiJga7GDwRxw)：本仓库的 **“判据 → 执行 → 验收”** 三段式工程治理理念、公式出处化与显式假设记录、以 Fluent 实测为准的刚性门禁（严禁调阈值掩盖）、版本质量差值对比以及 ANSYS 许可证红线均受该文启发（仅借鉴方法论思想，原文未公开源码，本仓库全部脚本与文档均为独立原创实现）。

完整的流体力学经验公式文献出处（Blasius 1908、Schlichting 1979、Petukhov 1970）以及第三方协议与商标声明，详见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。如需在论文或工程报告中引用本仓库，可直接点击 GitHub 右侧 **Cite this repository**（基于标准 [CITATION.cff](./CITATION.cff)）。

---

## 兼容性与说明

- **Ansys Fluent 版本**：已在 **Ansys Fluent 2023 R1 (`v231`)** 验证，脚本自动识别本机任意 `AWP_ROOT*` 版本（`v231` / `v232` / `v241` / `v242` / `v251` 等）。
- **PyFluent 环境**：建议在独立 Python 3.10–3.12 Conda/虚拟环境中安装：`pip install "ansys-fluent-core>=0.20,<0.35" numpy pandas matplotlib`。
- **免责声明**：本项目为独立开源社区 Skill，与 ANSYS, Inc. 无官方隶属关系；运行求解功能需本机具备合法授权的 Ansys Fluent。

## 开源协议

基于 [MIT License](./LICENSE) 开源，欢迎 Star、Fork 与提交 PR 共同完善！
