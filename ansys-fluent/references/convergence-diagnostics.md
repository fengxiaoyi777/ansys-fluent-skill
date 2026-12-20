# Ansys Fluent 求解发散与常见故障诊断手册（Fluent Doctor）

当 Fluent 求解器出现报错、残差震荡或物理量异常时，按下列 **症状 → 根因排查 → 规范修复动作** 逐项定位，严禁盲目调低收敛标准掩盖问题。

| 编号 | 典型症状（Transcript / 控制台） | 高概率根因 | 规范排查与修复步骤 |
| :--- | :--- | :--- | :--- |
| **F1** | 前 1–10 步即报 `Floating point exception` 或 `AMG solver diverged` | 负体积/极差网格单元、边界条件量级错误（单位错 1000 倍）、初始化与入口不匹配 | 1. 跑 `/mesh/check` 与 `/mesh/quality` 查负体积和最小 OQ；<br>2. 核对 SI 单位与材料物性（密度/黏度是否非正）；<br>3. 先用一阶迎风 + 降低 Pseudo-Transient 时间步长因子（0.1–0.2）冷启动 50 步再切二阶。 |
| **F2** | 动量残差降到 `1e-4`，但 `continuity` 一直卡在 `1e-1 ~ 1e-2` | 稳态强非定常涡脱落、进出口压力边界冲突、网格过渡突变 | 1. 观察 `monitors.out` 是否呈周期震荡（若是，改瞬态求解）；<br>2. 检查质量通量净不平衡是否 < 0.1%；<br>3. 切换 `Coupled` 压力-速度耦合，避免两个压力边界压差设置过小或矛盾。 |
| **F3** | 出口持续出现 `reversed flow in N faces on pressure-outlet` | 出口离回流/分离区太近，或出口回流温度/湍流设置不合理 | 1. 优先向下游延长出口段 5–10 倍水力直径；<br>2. 短期无法改几何时，检查回流方向（`From Neighboring Cell`）及回流温度/组分，确保监控的物理量仍收敛。 |
| **F4** | 频繁提示 `turbulent viscosity limited to viscosity ratio of 1.000000e+05` | 远场/死水区网格极粗、入口湍流强度/黏度比过大、或局部极差网格 | 1. 核对入口 `Turbulent Intensity`（通常 1%–5%）与 `Turbulent Viscosity Ratio`（通常 2–10）；<br>2. 定位高 `turbulent-viscosity-ratio` 区域，若是局部畸变网格导致则重画网格。 |
| **F5** | 温度发散、出现 `T < 1 K` 或 `T > 5000 K` 限幅告警 | 热源量级错误（W 与 W/m³ 混淆）、CHT 交界面未耦合、自然对流未开浮升力/Boussinesq 配错 | 1. 核对体热源单位（Fluent 要求 `W/m^3`）；<br>2. 检查流固界面是否为 `Coupled Wall`；<br>3. 降低能量方程松弛因子（如 `0.85` -> `0.7`）或改小伪时间步长。 |
| **F6** | VOF / 多相流瞬态发散或界面涂抹严重 | 时间步长过大导致界面 Courant 数 `Co > 1`、未开启 `Implicit Body Force` | 1. 缩小时间步长使局部 `Co < 0.5`（或启用自适应时间步长）；<br>2. 勾选 `Implicit Body Force`；<br>3. 先算稳定单相/初场再 patch 第二相。 |
| **F7** | 动网格 / 滑移网格报 `Negative cell volume detected` | 单步位移超过局部网格尺寸、Remeshing 尺度阈值不合理 | 1. 求解前先做 `Preview Mesh Motion`；<br>2. 减小时间步长（旋转机械控制在每步转过 0.5°–3°）；<br>3. 放宽 Smoothing 刚度或收紧 Remeshing 最小/最大长度尺度。 |
| **F8** | 加载 UDF 后崩溃、卡死或并行结果随核数变化 | 未隔离 `Host` / `Compute Node`、未跳过 ghost cell 或缺少 `PRF_GRSUM1` 归约 | 按 [udf-standards.md](./udf-standards.md) 检查 `#if !RP_HOST`、`begin_c_loop_int`、`PRINCIPAL_FACE_P` 与 `PRF_GRSUM1`；先在单核验证逻辑再切多核对比。 |

## 故障排查基本原则

1. **先查网格与单位，再调松弛因子**：80% 的发散源于网格畸变或边界单位错误，不要靠把松弛因子压到 `0.05` 硬撑。
2. **保留发散前的 `.cas.h5` 与 `.trn`**：每次改动只变一个变量，方便通过 `parse_fluent_qa.py` 对比定位根因。
3. **网格无关性验收**：关键工况务必用 [gci_check.py](../scripts/gci_check.py) 跑粗/中/细三套网格的 ASME GCI 检验（推荐 `GCI_fine <= 2%`）。
