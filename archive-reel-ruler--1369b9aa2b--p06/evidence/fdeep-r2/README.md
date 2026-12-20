# P06 · Calc 收件误拒复验

工单 `FDEEP-1369B9AA2B-P06-R2` 的基线是 PR #68 的 `414927a49a44e4f0e6833e68cf33eb48cdee67d9`。验证使用 LibreOfficeDev 26.8.0.0.alpha0，构建 `2c87e51eeaa2b413ff4ae097b2705eea1995d8e5`，以无界面 Calc 运行。原估算和原校验器所在的 `ruler.py` 的 Git blob 是 `fa5a5ec28457ff56fd5acbaf3b4bd73ffa93231e`。

## 可复现的输入

[工单中的正控 XLSX](reported.xlsx) 的 SHA-256 是 `051d4e6c9adedb6d7af90f58b0595c107394c960eba24ca72ea172e89fb34045`。比对四份独立生成的 R1 工作簿后，从[归档的 Calc 正控](../fdeep-r1/owner/text.xlsx)恢复了这一精确字节序列。修改处是 ZIP 本地头和中央目录内的 20 个 DOS 写出时间，设为 `2026-12-04 18:11:22`；它们是容器元数据。两个 7,168 字节的文件相差 40 字节，10 个成员的内容逐字节相等，整个恢复文件的摘要与工单吻合。

[原清单 CSV](../fdeep-r1/owner/catalog.csv) 含 5 卷、6 情景、20 列，SHA-256 为 `47a0f0c1debd2cdef59e6efa63fc24d2a5097d9ee1560181f0c3ee8aa85560ab`。负控为此前由 Calc 通用格式生成的[工作簿](../fdeep-r1/owner/general.xlsx)，SHA-256 为 `a6046b265c23924fff2f95761ab71fa88ffe305ba088908ef2eca8ea1e013ba8`。

## 进程和校验边界

本机的 `soffice` 启动器会将显式的 `-env:UserInstallation=…` 传给原生启动器。基线已在不同收件调用中使用私有配置和导出目录。另用 R1 工作簿做了 1 次串行和 3 对同时读取同一物理文件的直接转换。从 Linux `/proc` 观察到每次的 `oosplash` 与 `soffice.bin` 都收到了相应配置参数；7 个输出均为 996 字节，与原表逐格相同。[进程参数与产物记录](records/shared-source-processes.json.gz)

收件先等宿主退出，再对私有目录内的预期产物调用 `lstat`。只有操作系统明确返回文件不存在时才记录诊断、再启动一次；两次的 Calc 配置和输出目录不同。无法读取文件状态、进程异常且留下文件、空文件、无效工作簿、原校验失败、与原清单字段不符或输出路径已存在，均使交接失败。正式目标始终在原校验及逐字段核对通过后创建。

另有一项针对错误处理的单元测试。在非 root 的 POSIX 进程中，将已有文件的父目录设为 `000`，`lexists` 会返回假，而 `lstat` 抛出 `PermissionError`。测试实际改变目录权限，并用受控的进程返回来确认程序只调用一次转换器。[单元测试输出](records/unit.txt)

## 精确样本的普通收件

|同一输入在每一版的操作|R1 基线|R2 候选|
|---|---|---|
|同目录 `work.xlsx` + `catalog.csv`，串行 3 次|3/3|3/3|
|同目录 `catalog.xlsx` + `catalog.csv`，串行 3 次|3/3|3/3|
|分目录的 `catalog.xlsx` 与原清单，串行 3 次|3/3|3/3|
|隔离的两个收件进程同时启动，3 对|6/6|6/6|
|通用格式 XLSX 实际生成 CSV 后字段失真|原生退出 0，962 字节；收件退出 2|原生退出 0，962 字节；收件退出 2|
|目标文件原有内容|退出 2，原字节保留|退出 2，原字节保留|

每次合法收件都由一次原生导出产生 996 字节，逐格 120/120，原校验器对测量底稿退出 0。通用格式为 106/120，收件在派生字段 `DEMO-E / m_lo` 处拒绝；另外执行的原校验器对测量底稿报告缺少 `('000123', '24')`，退出 2。两版都没有发布损坏结果，已有目标的对照均未启动 Calc。两版在普通矩阵均未自然重现工单的间歇误拒；该次原生退出码、是否留下部分文件以及触发原因仍待确认。

## 首次没有产物时

|人为施加的条件|原生进程及产物|基线收件|候选收件|
|---|---|---|---|
|只在第一次拒绝暂存目录写入|第一次退出 1，错误 `0x507 / Io / Access`，无 CSV|退出 2|第二次退出 0，996 字节；120/120，收件退出 0|
|只在第一次初始化后立即结束|第一次退出 0，无 CSV|退出 2|第二次退出 0，996 字节；120/120，收件退出 0|
|每次均拒绝暂存目录写入|每次退出 1，无 CSV|一次后退出 2|两次后退出 2，未发布|
|允许导出通用格式工作簿|第一次退出 0，962 字节，14 格失真|一次后退出 2|一次后退出 2，未发布|

每个获准重试的案例都记录到两个不同的配置 URI 和两个不同的暂存输出目录。临时写入失败和初始化后退出是两个可复跑的原生故障对照，不能据此断定报告者当时遇到了其中任何一种。兜底仅覆盖首次缺失产物且第二次能正常完成的情形。

[逐次收件结果](records/cases.tsv)包含应用与原生进程各自的退出码、输出大小、字段计数和发布状态。原始 JSON 保留了 stdout、stderr、实际临时路径和并行时间区间，可用 `gzip -dc 文件名` 读取。

- 普通收件矩阵的[基线原始记录](records/exact-baseline.json.gz)与[候选原始记录](records/exact-candidate.json.gz)
- 定向故障试验的[基线原始记录](records/exact-fault-baseline.json.gz)与[候选原始记录](records/exact-fault-candidate.json.gz)
- 从底稿生成 `catalog.csv`，同目录打包为 `catalog.xlsx` 并交回的[命令和结果](records/pack.json)

## 从干净版本重跑

以下命令从包含此修复的仓库根目录执行。普通矩阵需要 Python 3.9+ 和可执行的 `soffice`。定向试验还需要以 POSIX 普通用户运行，并能对试验自身的暂存目录修改权限。

```sh
repo=$(git rev-parse --show-toplevel)
p=archive-reel-ruler--1369b9aa2b--p06
src="$repo/$p"
testdir=$(mktemp -d)
mkdir "$testdir/base"
git -C "$repo" archive "414927a49a44e4f0e6833e68cf33eb48cdee67d9:$p" | tar -x -C "$testdir/base"
cd "$src"
fixture="$src/evidence/fdeep-r2/reported.xlsx"
digest=051d4e6c9adedb6d7af90f58b0595c107394c960eba24ca72ea172e89fb34045
python3 -B evidence/fdeep-r2/matrix.py "$testdir/base" "$testdir/base-matrix" --workbook "$fixture" --workbook-sha256 "$digest"
python3 -B evidence/fdeep-r2/matrix.py "$src" "$testdir/fixed-matrix" --workbook "$fixture" --workbook-sha256 "$digest"
python3 -B evidence/fdeep-r2/missing_output.py "$testdir/base" "$testdir/base-fault"
# 上一条在基线预期退出 1，分项保存在 base-fault/report.json。
python3 -B evidence/fdeep-r2/missing_output.py "$src" "$testdir/fixed-fault"
python3 -B -m unittest -v
```

普通矩阵为每个应用调用复制独立输入。每轮依次测试同目录不同名、同目录同名、同名分目录，重复三轮，再用屏障同时发起两个隔离收件，共三对。观察器透传原生参数和输出流，在应用清理暂存前复制实际导出的 CSV；每次记录配置 URI、输出目录、进程 PID、起止时间、退出码、字节数与 SHA-256，并核对并行原生区间确有重叠。

定向试验用真实 Calc 区分“进程结束”与“转换完成”。一次性及持续写入拒绝都只作用于新暂存输出目录，并由试验先验证操作系统确实拒写。另一组只在第一次向宿主传入其文档选项 `--terminate_after_init`，观察正常退出而无文档转换。通用格式组将已转换且字面受损的 CSV 交给原校验器；接收端与独立原校验命令分别记录结果。
