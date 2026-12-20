# Ansys Fluent 后处理、可视化与 MCP 协同指南

本手册覆盖 **PyFluent-Visualization（3D 云图/矢量/流线）**、**无头收敛曲线绘图脚本**、**Fluent 原生出图与 ParaView/CGNS 导出**，以及与 Ansys 官方 **`pyfluent-mcp`** 的协同方式。

## 1. PyFluent-Visualization 自动化 3D/2D 可视化

Ansys 官方开源库 [`ansys/pyfluent-visualization`](https://github.com/ansys/pyfluent-visualization)（MIT）基于 PyVista 与 Matplotlib，可在 Python 脚本中直接生成无头 3D 物理场图与 2D 曲线图：

```bash
pip install ansys-fluent-visualization
```

### 无头生成 3D 截面云图与速度矢量模板

```python
import pyvista as pv
from ansys.fluent.visualization import Graphics, Plots
from ansys.fluent.visualization.pyvista import pyvista_windows_manager

# 无头模式（避免服务器/批处理弹窗卡死）
pv.OFF_SCREEN = True

graphics = Graphics(session=solver)

# 1. 定义截面（Plane）
plane = graphics.Surfaces["mid_plane"]
plane.definition.type = "plane-surface"
plane.definition.plane_surface.creation_method = "xy-plane"
plane.definition.plane_surface.z = 0.0

# 2. 定义静压云图（Contour）
contour = graphics.Contours["pressure_contour"]
contour.field = "pressure"
contour.surfaces_list = ["mid_plane"]
contour.display("win_pressure")
pyvista_windows_manager.save_graphic("win_pressure", "pressure_midplane.png")

# 3. 定义速度矢量（Vector）
vector = graphics.Vectors["vel_vector"]
vector.surfaces_list = ["mid_plane"]
vector.scale = 2.0
vector.display("win_vector")
pyvista_windows_manager.save_graphic("win_vector", "velocity_vectors.png")

# 4. 2D XY 曲线图（沿壁面/中心线分布）
plots = Plots(session=solver)
xy_plot = plots.XYPlots["wall_pressure"]
xy_plot.node_values = True
xy_plot.y_axis_function = "pressure"
xy_plot.surfaces_list = ["wall"]
xy_plot.plot("win_xy")
```

## 2. 自动化收敛与物理量监测出图（`scripts/plot_fluent_monitors.py`）

求解完成后，可直接运行内置无头绘图脚本，将 `monitors.out`（以及可选的 `.trn` 残差日志）自动渲染为高分辨率 PNG 报告图：

```bash
python scripts/plot_fluent_monitors.py \
  --monitor monitors.out \
  --trn run_transcript.trn \
  --out-dir report_figures
```

- 自动采用 Matplotlib `Agg` 无头后端，适合批处理和 CI 环境。
- 输出 `monitors_history.png`（各物理量监测历程 + 尾部波动率标注）与 `residuals_history.png`（对数坐标残差曲线）。

## 3. Fluent 原生 TUI 无头导出（ParaView / 外部后处理）

当需要在 ParaView、Tecplot 或自定义 Python 管线中做深度后处理时，可在 `.jou` 末尾追加中性场数据导出：

```scheme
; 1. 导出 CGNS（推荐，保留体网格与边界物理场，ParaView 原生支持）
/file/export/cgns "results_field.cgns" () yes velocity-magnitude pressure temperature wall-shear y-plus () no

; 2. 导出关键面 ASCII CSV 数据（用于 Pandas/Matplotlib 精确对比实验数据）
/file/export/ascii "wall_profile.csv" wall () yes pressure wall-shear y-plus () no

; 3. 导出 Fluent 原生高分辨率截图（需图形或无头渲染支持）
/display/set/picture/driver png
/display/set/picture/x-resolution 1920
/display/set/picture/y-resolution 1080
/display/save-picture "fluent_scene.png"
```

## 4. 与 Ansys 官方 `pyfluent-mcp` 协同

若希望 AI 助手在交互式会话中直接探查实时 Settings Tree、对比两个 `.cas.h5` 文件差异或实时截屏，可搭配 Ansys 官方开源 MCP 服务器 [`ansys/pyfluent-mcp`](https://github.com/ansys/pyfluent-mcp)（Apache-2.0，需 Python 3.12+）：

```bash
pip install ansys-fluent-mcp
```

- **职责分工**：`ansys-fluent` Skill 提供工程判据、公式规划、门禁红线与批处理脚本；`pyfluent-mcp`（或通用 CAD/CAE MCP）提供实时会话连接与求解器执行通道，两者互补不冲突。
