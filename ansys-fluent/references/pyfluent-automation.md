# PyFluent (`ansys-fluent-core`) 自动化与参数化指南

## 1. 环境准备（适配 Ansys Fluent 2023 R1 / v231）

- **环境变量**：确认系统已设置对应版本的 `AWP_ROOT<ver>`（例如 `AWP_ROOT231=C:\Program Files\ANSYS Inc\v231`，若未设置可在脚本中通过 `os.environ` 显式指定）。
- **Conda / 虚拟环境安装**（推荐使用 Python 3.10–3.12 避免 gRPC 依赖冲突）：
  ```bash
  conda create -n pyfluent python=3.11 -y
  conda activate pyfluent
  pip install "ansys-fluent-core>=0.20,<0.35" numpy pandas matplotlib
  ```
- **版本兼容注意**：Fluent `v231` 支持 gRPC PyFluent 会话；部分新版 Settings API 属性在 23.1 中可能名称略有差异，遇到 `AttributeError` 时优先使用 `solver.tui.*` 作为稳定回退，或先用 `dir(obj)` / `obj.get_state()` 自省。

## 2. 标准会话启动与安全退出模板

始终使用 `try / finally` 确保 `session.exit()` 被调用，避免残留 `fl*.exe` 进程占用许可证：

```python
import os
import ansys.fluent.core as pyfluent

# 如未在系统环境变量中设置，可按本机安装路径取消下行注释：
# os.environ.setdefault("AWP_ROOT231", r"C:\Program Files\ANSYS Inc\v231")

solver = pyfluent.launch_fluent(
    product_version="23.1.0",
    mode="solver",
    precision="double",
    processor_count=4,
    show_gui=False,
    cleanup_on_exit=True,
)
try:
    solver.file.read_case(file_name="model.cas.h5")
    # --- 设置与求解 ---
    solver.solution.initialization.hybrid_initialize()
    solver.solution.run_calculation.iterate(iter_count=300)
    solver.file.write_case_data(file_name="result.cas.h5")
finally:
    solver.exit()
```

## 3. Watertight Geometry 网格 + 求解一体化流程

当输入为 CAD（`.scdoc` / `.step` / `.stp`）时，启动 `mode="meshing"` 后可无缝切换到求解器：

```python
meshing = pyfluent.launch_fluent(
    product_version="23.1.0",
    mode="meshing",
    precision="double",
    processor_count=4,
    show_gui=False,
)
try:
    wt = meshing.workflow
    wt.InitializeWorkflow(WorkflowType="Watertight Geometry")
    wt.TaskObject["Import Geometry"].Arguments = {"FileName": "part.step", "LengthUnit": "mm"}
    wt.TaskObject["Import Geometry"].Execute()
    # 按需配置 Local Sizing -> Generate Surface Mesh -> Describe Geometry
    # -> Update Boundaries -> Update Regions -> Add Boundary Layers -> Generate Volume Mesh
    solver = meshing.switch_to_solver()
    # 在 solver 中继续物理模型与求解
finally:
    try:
        solver.exit()
    except Exception:
        meshing.exit()
```

## 4. 参数化扫描 / DOE 自动化规范

1. **复用单次会话**：尽量在一个 Fluent 会话中循环修改边界条件并续算（或重初始化），避免反复重启浪费许可检出时间；若工况差异极大（如更换网格/物理模型），则每个工况独立读取基准 `.cas.h5`。
2. **输出目录隔离**：每个工况写入独立子目录 `runs/case_<id>/`，包含 `case_<id>.cas.h5`、`monitors.out` 与 `summary.json`。
3. **断点续跑**：扫描前检查 `runs/case_<id>/summary.json` 是否已标记 `"converged": true`，支持跳过已完成工况。
4. **结构化汇总**：使用 `pandas.DataFrame` 汇总所有工况的输入参数、残差终值、质量/能量不平衡率与目标输出量，导出 `doe_results.csv`。

## 5. 常见坑点排查

- **启动超时或端口冲突**：检查防火墙是否放行本机 loopback gRPC 端口，或传 `start_timeout=180`。
- **中文路径报错**：Fluent 求解器与 PyFluent 路径中**严禁包含中文或特殊字符**，统一使用纯英文路径。
- **Settings API 与 TUI 混用**：在 `v231` 中，多相流、UDF 编译挂钩、复杂 Report Definition 等操作若 Settings API 报错，可直接调用 `solver.tui.define...` / `solver.tui.solve...`。
