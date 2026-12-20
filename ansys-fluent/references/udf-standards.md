# Ansys Fluent C UDF 编写、并行安全与编译规范

## 1. 基本编写规范

- 头文件必须以 `#include "udf.h"` 开头（使用 DPM/多相/动网格时按需引入 `dpm.h`、`sg_mphase.h`、`dynamesh_tools.h`）。
- **双精度浮点类型**：统一使用 Fluent 宏 `real` 而非 `float`，常量与数学函数使用双精度（如 `pow`, `sqrt`, `exp`），并做除零保护（如 `MAX(denom, 1e-12)`）。
- **单位制**：Fluent 内部求解器严格采用 **SI 国际单位制**（m, kg, s, K, Pa, W, rad/s），UDF 中所有输入输出必须为 SI 单位。

## 2. 常用宏速查与选型

| 场景 | 推荐宏 | 关键注意事项 |
| :--- | :--- | :--- |
| 速度/温度/组分边界分布 | `DEFINE_PROFILE(name, t, i)` | 使用 `begin_f_loop(f, t)` + `F_PROFILE(f, t, i) = ...` |
| 质量/动量/能量/组分源项 | `DEFINE_SOURCE(name, c, t, dS, eqn)` | **必须给出线性化导数 `dS[eqn]`**（负斜率利于收敛：`dS[eqn] <= 0`） |
| 变物性（密度/黏度/导热） | `DEFINE_PROPERTY(name, c, t)` | 避免返回负数或零，必须加 `MAX(..., min_val)` 限幅 |
| 每步前全局更新/统计 | `DEFINE_ADJUST(name, d)` | 每次迭代都执行，避免在循环内做文件 I/O |
| 手动触发一次性计算 | `DEFINE_ON_DEMAND(name)` | 适合调试、初始化检查、自定义后处理 |
| 刚体运动（动网格） | `DEFINE_CG_MOTION(name, dt, vel, omega, time, dtime)` | 仅更新 `vel[3]` 与 `omega[3]` |
| 自定义节点变形（动网格） | `DEFINE_GRID_MOTION(name, d, dt, time, dtime)` | 用 `SET_DEFORMING_THREAD_FLAG` 并防止重复移动共享节点（`NODE_POS_NEED_UPDATE`） |

## 3. 并行（MPI）安全审查清单（高频雷区）

Fluent 默认多核并行（`Host` + `Node 0..N-1`），**未做并行适配的 UDF 极易导致结果错误或崩溃**：

1. **隔离 Host 与 Compute Nodes**：
   - 网格循环（`thread_loop_c`, `begin_c_loop`, `begin_f_loop`）必须包裹在 `#if !RP_HOST ... #endif` 中。
   - 文件读写与控制台汇总打印应仅在 Host 或 Node 0 执行（`#if RP_HOST` 或 `if (I_AM_NODE_ZERO_P)`），避免多核同时写同一文件造成损坏。
2. **避免边界重叠单元重复累加**：
   - 单元循环遍历内部单元用 `begin_c_loop_int(c, t)`（跳过外部 ghost cell），或配合 `PRINCIPAL_FACE_P(f, t)` 防止分区交界面（partition face）被两个核重复统计。
3. **跨核全局归约（Global Reduction）**：
   - 求和/极值必须使用 Fluent 并行宏：`PRF_GRSUM1(val)`、`PRF_GRMAX1(val)`、`PRF_GRMIN1(val)`（并在 `#if RP_NODE` 中调用）。
4. **传递标量给 Host**：需要时使用 `node_to_host_real_1(val)` 或 `host_to_node_real_1(val)`。

## 4. 多相流 UDF 前置防呆校验（`sg_mphase` / `mp_n`）

编写多相流 UDF 时，无需绕道查询 Scheme 变量，可直接使用 `udf.h`（内置引入 `sg_mphase.h`）导出的全局变量在 `DEFINE_INIT` / `DEFINE_ADJUST` / `DEFINE_ON_DEMAND` 开头做算例配置自检，防止模型或相数配错导致静默算错：

- **核心变量**：
  - `sg_mphase`（`MP_Model` 枚举）：`MP_OFF`（单相）、`MP_VOF`、`MP_HOMOGENEOUS`（无滑移 Mixture）、`MP_DRIFT_FLUX`（含滑移速度 Mixture）、`MP_MULTI_FLUID`（Eulerian）。
  - 布尔标志：`mp_vof`、`mp_hom`、`mp_drift`、`mp_mfluid`，以及 `mp_mixture`（注意：**VOF 与 Mixture 下均为 1，Eulerian 下为 0**）。
  - `mp_n`（`int`）：当前算例相数（单相为 `0`，多相为实际相数）。
- **防呆自检模板**：
  ```c
  #include "udf.h"

  static void assert_multiphase_setup(MP_Model expected_model, int min_phases)
  {
      if (sg_mphase != expected_model || mp_n < min_phases)
      {
          Error("UDF setup mismatch: sg_mphase=%d (expected %d), mp_n=%d (min %d)\n",
                (int)sg_mphase, (int)expected_model, mp_n, min_phases);
      }
  }
  ```

## 5. Windows 平台编译与无头挂钩（Fluent 2023 R1 / v231）

- **内置 Clang 编译器（推荐，零 VS 依赖）**：Fluent 2023 R1 在 Windows 上自带内置 Clang 编译器，可在 GUI 勾选 *Use Built-in Compiler*，或在 TUI 编译命令中直接启用，无需单独配置 Visual Studio 环境变量。
- **路径与命名规范**：UDF 源码 `.c` 所在目录和 `libudf` 目录必须为**纯英文无空格路径**。
- **TUI 自动编译与加载模板**：
  ```scheme
  ; 使用内置编译器编译 my_udf.c 到 libudf
  /define/user-defined/compiled-functions/compile "libudf" yes "my_udf.c" "" ""
  /define/user-defined/compiled-functions/load "libudf"
  ```
- **释放已加载的 UDF**：重新编译前若提示 `libudf.dll` 被占用，需先执行 `/define/user-defined/compiled-functions/unload "libudf"`。

## 6. 交付前静态审查清单

在编译或运行任何 UDF 前，逐项核对：
- [ ] 是否包含 `#include "udf.h"` 且无未声明变量？
- [ ] `DEFINE_SOURCE` 是否设置了 `dS[eqn]` 且无除零/负物性风险？
- [ ] 多相流 UDF 是否使用 `sg_mphase` / `mp_n` 校验了算例模型与相数？
- [ ] 并行模式下是否区分了 `#if !RP_HOST` / `begin_c_loop_int` / `PRF_GRSUM1`？
- [ ] `C_UDMI(c, t, idx)` / `C_UDSI(c, t, idx)` 索引是否小于 Fluent 中已分配的 UDM/UDS 数量？
- [ ] 所有物理量是否均为 SI 单位？
