# Ansys Fluent TUI Journal (`.jou`) 批处理与无头求解规范

## 1. 无头批处理防卡死铁律

Fluent 在无头模式（`-g`）下遇到交互确认（如“是否覆盖已有文件”）会直接挂起直到超时。**每个 `.jou` 文件开头必须写入以下标准头**：

```scheme
; === Standard Non-Interactive Header ===
/file/set-batch-options no yes no
; 参数含义: confirm-overwrite=no, exit-on-error=yes, hide-questions=no
/file/start-transcript "run_transcript.trn"
```

- **路径规范**：`.jou` 中所有文件路径必须使用**纯英文路径**和**正斜杠 `/`**（或双引号包裹），禁止含中文。
- **双精度优先**：求解器维度默认使用 `3ddp`（或 `2ddp`），避免单精度在传热、多相流、细长流道中出现截断误差。
- **末尾安全退出**：文件末尾必须显式包含 `/file/stop-transcript` 与 `/exit yes`。

## 2. 通过 MCP 工具调度无头求解

优先使用 `cad_cad` 的 `ansys_mechanical_or_fluent_run` 调度本机 Windows Fluent：

```json
{
  "solver": "fluent",
  "run_on": "windows",
  "analysis_type": "cfd_steady",
  "input_path": "D:/cases/pipe/pipe.cas.h5",
  "nproc": 4,
  "async_mode": true,
  "script_or_journal": "/file/set-batch-options no yes no\n/file/read-case \"D:/cases/pipe/pipe.cas.h5\"\n/mesh/check\n/solve/initialize/hyb-initialization\n/solve/iterate 300\n/report/fluxes/mass-flow yes () no\n/file/write-case-data \"D:/cases/pipe/pipe_out.cas.h5\"\n/exit yes\n"
}
```

- **长任务（预计 > 60s）**：务必设置 `async_mode=true`，随后使用 `action="status", job_id="..."` 轮询状态，需要中止时用 `action="cancel", job_id="..."`。
- **本地命令行参考**（仅在用户要求直接生成 `.bat`/`.ps1` 启动脚本时使用）：
  ```powershell
  & "$env:AWP_ROOT231\fluent\ntbin\win64\fluent.exe" 3ddp -g -t4 -i "run.jou" > "stdout.log" 2>&1
  ```

## 3. 稳态与瞬态标准 Journal 骨架

### 稳态（Steady）

```scheme
/file/set-batch-options no yes no
/file/start-transcript "steady_run.trn"
/file/read-case "base.cas.h5"

; 1. 网格检查
/mesh/check
/mesh/quality

; 2. 定义物理量报告与输出文件（示例：入口总压与质量流量）
/solve/report-definitions/add p_in surface-areaavg field total-pressure surface-names inlet () q
/solve/report-files/add rfile_monitors report-defs (p_in) file-name "monitors.out" frequency 1 q

; 3. 自动保存（每 200 步保存一次，最多保留 2 份）
/file/auto-save/data-frequency 200
/file/auto-save/retain-most-recent-files yes
/file/auto-save/max-files 2

; 4. 初始化与求解
/solve/initialize/hyb-initialization
/solve/iterate 500

; 5. 守恒性通量报告
/report/fluxes/mass-flow yes () no
/report/fluxes/heat-transfer yes () no

; 6. 写出结果并退出
/file/write-case-data "steady_solved.cas.h5"
/file/stop-transcript
/exit yes
```

### 瞬态（Transient）关键差异

- 启用瞬态与二阶隐式时间格式：
  ```scheme
  /define/models/unsteady-2nd-order? yes
  /solve/set/time-step 0.001
  /solve/dual-time-iterate 200 20
  ; 200 个时间步，每步最多 20 次内迭代
  ```
- 按时间步自动保存：`/file/auto-save/save-data-file-every flow-time` 或 `time-step`。

## 4. Transcript 日志与 Monitor 解析要点

求解结束后，务必检查 `.trn` 与 `monitors.out`：
1. **错误关键词扫描**：检查 `Error:`, `Divergence detected`, `floating point exception`, `reversed flow`, `turbulent viscosity limited`。
2. **残差提取**：提取最后 20 步的 `continuity`, `x-velocity`, `y-velocity`, `z-velocity`, `energy`, `k`, `omega`/`epsilon` 残差趋势。
3. **通量平衡**：解析 `/report/fluxes/mass-flow` 与 `/report/fluxes/heat-transfer` 的 `Net` 行，计算相对进出口总量的不平衡百分比。
