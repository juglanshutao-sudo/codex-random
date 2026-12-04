# P06 · 两个 Calc 交接请求共用本机队列

工单 `FDEEP-1369B9AA2B-P06-R3`，基线为 PR #68 的 `5a912c9a9543a2de908429d49b841eba65cc2377`。另一台同构建宿主记录到两个并发请求的首次 launcher 均返回 137 且无产物，各重试一次后仅一份成功。137 的原因仍未确认。本轮直接测量两份 CLI 同时存活时，实际原生转换的起止时间。

实测环境为 Linux x86_64、Python 3.12.14、LibreOfficeDev 26.8.0.0.alpha0，构建 `2c87e51eeaa2b413ff4ae097b2705eea1995d8e5`。使用[工单精确 XLSX](../fdeep-r2/reported.xlsx)，SHA-256 为 `051d4e6c9adedb6d7af90f58b0595c107394c960eba24ca72ea172e89fb34045`。原清单为 5 卷、6 个情景、每行 20 列；原估算及校验器 `ruler.py` 的 Git blob 为 `fa5a5ec28457ff56fd5acbaf3b4bd73ffa93231e`。[R2 基线及原始记录](../fdeep-r2/README.md)

## 锁的范围与时限

每个有效 UID 在本地 `/tmp` 有一个本工具专用的私有目录。交接命令用 `O_DIRECTORY | O_NOFOLLOW` 打开目录，核对所有者及权限，在该目录描述符上取得 Linux `flock` 独占锁。不同工作目录、代码副本和 `TMPDIR` 的请求只要共享这个 inode 就能相互等待。所有等待者都按自己的单调时钟期限获取锁。此设计的支持范围是同一 Linux 主机、同一有效用户、共享同一本地 `/tmp` 的交接进程。

入队默认最多等待 120 秒。`--queue-timeout` 接受有限的非负秒数，放在 `pack` 或 `receive` 前。到期返回 2，提示可稍后重试或调整等待上限。入场后再次检查目标是否已存在；每次转换用全新的配置和输出目录，原生缺产物时至多再试一次。交接持锁至核对和发布结束，发布仍使用独占创建。用户启动的其他程序和原始 `ruler.py` 命令均不参与这把锁。

锁描述符随命令传给前台原生启动器。持有者只关闭自己的描述符，内核在最后一份引用关闭时释放锁。目录留在原位，后来的进程锁同一 inode。强制终止 CLI 可留下该次私有暂存目录；继任者使用自己的目录和配置。

## 实跑结果

|操作|负责人观察结果|
|---|---|
|R2 基线的两份重叠收件|两份 CLI 同时存活，原生进程重叠 13.916 秒。两份均为 120/120，本机未复现报告中的 137。|
|R3 同时收取同目录的 `catalog.xlsx` 和 `work.xlsx`|两份 CLI 重叠 15.615 秒，两次原生调用间隔 156.6 毫秒。两份各退出 0，120/120，均与串行收件的 996 字节逐字节相同。|
|打包另一份有效原表，同时收取原工作簿|打包的导入和试导出、收件的导出共 3 次，原生区间两两分离。两种数据分别通过原校验器。|
|两个不同卷号的合法工作簿竞争同一新输出|一份退出 0，目标与胜方已核对的回传字节相同。另一份入场重检目标后退出 2，原生调用 0 次。|
|仅改一格小数或使用通用格式|两组均完成一次真实转换。995 字节、119/120 的回传在 `pack_hi` 被拒；962 字节、106/120 的回传在 `m_lo` 被拒。均退出 2，无发布。|
|0.5 秒限时|等待 CLI 总时长 0.615 秒（含 Python 启动），退出 2，有超时提示，无原生调用及交接目标。|
|正在执行时终止持有者 CLI|在 `oosplash` 和 `soffice.bin` 中均看到同一个锁目录描述符。继任 CLI 启动时旧原生进程仍存活；旧进程退出约 0.10 秒后，新原生调用才开始。继任交接退出 0，120/120。|

原生区间使用单调时钟。回传字段数排除表头，串行及成对收件亦独立调用原 `ruler.py --verify … --against …` 通过 5 卷、6 情景。R2 的缺产物复验在本版仍按原上限运行。

- [原生调用逐次起止表](records/native-intervals.tsv) · [基线双请求](records/baseline.json.gz) · [R3 排队与字段对照](records/queue.json.gz)
- [超时、旧进程退出与继任者的完整记录](records/release.json)
- [R2 缺产物回归](records/retry.json.gz) · [单元测试](records/unit.txt)

## 复跑

从本项目目录运行下列命令，各输出目录须为新路径。普通复验使用两个直接启动的 CLI 进程，各自有独立的 `TMPDIR`。测试在等待任一 CLI 前先启动两个，并采样两者同时存活。观察器透传真实 `soffice`，记录原生进程 PID、单调起止时间、配置、输出大小与哈希。

```sh
testdir=$(mktemp -d)
python3 -B evidence/fdeep-r3/queue_replay.py . "$testdir/queue"
python3 -B evidence/fdeep-r3/release_replay.py . "$testdir/release"
python3 -B evidence/fdeep-r2/missing_output.py . "$testdir/retry"
python3 -B -m unittest -v
```

超时与异常释放复验还需本机提供 Linux `/proc` 和 `pidfd_open`。它先观察真实持有者的 `oosplash` 和 `soffice.bin`，以 0.5 秒期限发起第二份收件，然后仅终止测试自行创建的持有者 Python CLI。旧原生进程尚存活时再启动继任者，记录旧进程退出和新原生启动之间的顺序。

对照旧版时，从仓库根目录导出指定提交，用同一 R3 脚本检查旧版的双请求。这项“原生区间应分开”断言在基线预期退出 1。

```sh
repo=$(git rev-parse --show-toplevel)
p=archive-reel-ruler--1369b9aa2b--p06
mkdir "$testdir/base"
git -C "$repo" archive "5a912c9a9543a2de908429d49b841eba65cc2377:$p" | tar -x -C "$testdir/base"
python3 -B "$repo/$p/evidence/fdeep-r3/queue_replay.py" "$testdir/base" "$testdir/red" --pair-only
```
