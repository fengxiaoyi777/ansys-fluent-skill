# Fluent R23 (v231) 前处理双引擎、公式规划与验收门禁规范

本规范吸收了“判据 → 执行 → 验收”三段式工程治理框架，并针对本机 **Ansys Fluent 2023 R1 (`v231`) + PyFluent (`ansys-fluent-core 0.34.3`)** 进行了深度优化。

## 1. 三段式工程治理与红线

1. **判据先行（公式有出处、假设可追溯）**：
   - 生成网格前，先运行 `mesh_plan.py` 计算雷诺数、壁面摩阻系数、首层高度 $y_1$、边界层总厚与建议层数，输出 `config/mesh_plan.json`。
   - 任何几何图中未标注的估算尺寸，必须通过 `--assumption "..."` 显式写入 JSON，严禁静默猜测。
2. **双引擎前处理路由（发挥 R23 优势）**：
   - **3D 复杂几何 / 真实 3D 边界层 / CHT 多体共轭传热 / 旋转机械**：优先使用 **PyFluent R23 Watertight Geometry**（`Poly-Hexcore` + 多层棱柱边界层 + 共享拓扑 Share Topology），避免 Gmsh 3D 边界层正交质量过低的问题。
   - **2D / 2.5D 规则或参数化基准几何**：可使用 Gmsh / Build123d 快速生成结构化或非结构化网格，再交给 Fluent R23 做最终验收。
3. **严格验收（以 Fluent 实测为准，严禁调阈值掩盖）**：
   - 外部工具（Gmsh 等）的网格指标（如 `minSICN`）与 Fluent 指标打架时，**一律以 Fluent R23 真实导入读数为最终裁决**。
   - 默认刚性门禁：`Negative Volume == 0`、`Min Orthogonal Quality >= 0.10`、`Max Skewness <= 0.90`。
   - **不达标必须如实报 `FAIL` 并说明原因，严禁私自放宽阈值以换取通过**。
4. **ANSYS 许可证红线**：
   - 若 Fluent 启动遇到许可证错误，**最多重试 1 次**；仍失败则原样贴出报错文本并立即停止，**严禁改动任何 ANSYS 安装文件、环境变量或 FlexLM 许可配置**。

## 2. 多域拓扑与真实 $y^+$ 试算闭环

- **多域拓扑检查（针对 CHT 与旋转机械）**：
  - CHT 流-固交界面必须核实已生成 `Coupled Wall`（共享拓扑 `wall` + `wall-shadow` 或配对 `Mesh Interface`），无绝热缝隙。
  - MRF / Sliding Mesh 动静交界面必须核实 `Interface` 成对配对且无未配对孤立面。
- **Fast Pilot $y^+$ 闭环验收（弥补平板公式局限）**：
  - 经验公式给出的 $y_1$ 仅为初值；在复杂曲率、分离区、弯管或翼型驻点处，真实 $y^+$ 可能与估算差 2–5 倍。
  - 网格通过静态导入检查后，建议跑 **30–50 步快速试算**，从 Fluent 回读真实壁面 $y^+$（min / mean / p95 / max），若偏离目标区间再迭代 `_v2` 网格并用 `--compare` 输出两版质量差值。

## 3. 版本管理与脚本调用速查

使用你的 Python / PyFluent 环境运行：

1. **生成带公式出处的边界层与网格规划**：
   ```bash
   python scripts/mesh_plan.py \
     --rho 1.225 --mu 1.7894e-5 --vel 10.0 --length 0.5 --yplus 1.0 --growth 1.2 \
     --flow-type external_flat_plate --assumption "Inlet turbulence intensity assumed 5%" --out config/mesh_plan.json
   ```
2. **Fluent 无头导入校验 + 版本差值对比**：
   ```bash
   python scripts/fluent_mesh_check.py \
     --mesh "cases/demo/v2/mesh.msh.h5" --dim 3ddp --nproc 2 \
     --compare "cases/demo/v1/mesh_check.json" --out "cases/demo/v2/mesh_check.json"
   ```
3. **每次交付前的人工复核说明**：
   - 在输出报告开头写清：① 本版关键拓扑/尺寸判断；② 相比上一版的质量变化；③ 哪些位置仍可能存在风险需人工复核。
