# 过期队长与二选一

给每一单抽两台服务器。如果调度器看的是几秒前的队长，它有多久仍能选对？这个离散事件实验让随机、即时二选一、快照二选一接收完全相同的工作，再逐单查看它们各自队列中的真实状态。

## 跑一次

Python 3.10+，仅标准库。随附证据由 CPython 3.12.14 运行。在本目录执行以下命令。

```sh
python -B lab.py replay examples/herd.csv --out out/hand
python -B lab.py sample --batch 8 --seed 6300 --out out/burst.csv
python -B lab.py replay out/burst.csv --servers 12 --period 2 --out out/burst
python -B lab.py study --out out/study
python -B compare.py out/study --out out/analysis
python -B -m unittest -v
```

先读手算重放的 `out/hand/stale.csv` 最后一行。它看见 (1,0)，实际为 (1,2)，仍把请求交给 1 号台，等待 8 个平均服务时间。切换到 `fresh.csv` 可以追到时刻 1.1 的第二单被改派给 0 号台。这四单的两种二选一恰好平均都等 3；发现一次误判不等同于总体等待上升。[随附逐单重放](evidence/replay/stale.csv) · [默认实验数据与解读](evidence/RESULTS.md) · [更新周期内的四段测量及无刷新对照](evidence/DIAGNOSTICS.md)

## 自己的请求与实验

CSV 按到达顺序排列，列名与顺序固定为 `arrival,service,a,b,tie`。时间以平均服务时长为一单位，精度为百万分之一单位，单个输入值的绝对值上限为 10¹²。CSV 的逐单时间和服务台账按整数微刻精确导出，输入中小于一微刻的非零尾数会被拒绝。到达时间非负，服务时长为正。两候选互异，编号从 0 到台数减 1。平局位 0 选第一候选，1 选第二候选。`random` 固定取第一候选；在生成器中该候选均匀随机，在手工轨迹中它是明示的基线选择。输入错误给出原文件行号。

`sample` 与 `study` 使用相同的输入生成器。利用率为 ρ、台数为 n、批量为 B 时，整批到达率 nρ/B；每批同时送 B 单，间隔服从指数分布，每单的指数服务时长均值为 1，独立抽样并绑定请求。间隔与服务四舍五入至整数微刻，最小 1 微刻。用 `study --servers 8 --load 0.7 --batches 1,4 --periods 0,1,4 --horizon 300 --warmup 50 --reps 20 --seed 100 --out out/second` 更改实验。

同刻先完成服务，再在 0,T,2T,… 处发布全局队长，最后按输入行序分派。同一批中的即时策略可以看到前一单入队，快照在整个周期内冻结。队长包括正在服务的请求。T=0 表示每次分派前直接读取状态。排空阶段继续服务所有已到达请求。时间窗 [0,horizon) 内的请求构成服务台账；测量窗 [warmup,horizon) 按到达时刻纳入，即使某单在截止后才获服务也计等待。

| 输出 | 如何读 |
|---|---|
| `replay/{stale,fresh,random}.csv`（输出目录中三个文件） | 每行有两个候选、观察快照时刻与年龄、两份队长、选中台、开始与完成时间。wrong=1 表示选择了当时严格较长的队列。other_wait 为同一时刻另一候选的剩余工作。随机策略没有队长观测，相关字段留空。 |
| `replay/servers.csv`、`study/servers.csv` | 每台完成数、处理的服务量和最后完成时刻。每次执行按请求重算 FIFO 开工时刻，逐台核对服务总量、完成数。 |
| `study/replicates.csv` | 每个批量、种子、策略的测量数、均值、最近秩中位数及第 95 百分位、错选比例、真实选中队长和最大等待。 |
| `study/paired.csv` | 逐种子求“陈旧减基线”的平均等待差，再对复制等权平均。95% 区间按整次复制重抽 4000 次，并取经验 2.5% 和 97.5% 分位。mean_run_p95 表示各复制第 95 百分位的平均。 |
| `study/phase.csv`、`analysis/age.csv` | 每个正周期按快照年龄四等分，保留逐复制计数和所选队列相对另一队列的局部超额等待。空分段保留分母 0，汇总只用非空复制。 |
| `analysis/interaction.csv`、`analysis/late-minus-early.csv` | 从已存计数、复制表重算批量交互和末段减首段差。`compare.py` 默认比较 1 和 8，可指定 `--small` 与 `--large`。 |
| `study/settings.json` | 重放实验的参数，时间用精确的十进制字符串存储；用 sample 指定同一服务器数、负载、批量、种子和总时间即可导出某一次复制的逐单输入。 |

模型含独立同质 FIFO 服务台且无容量上限。该错选指标基于队长；服务时长不同，队长较长不必然意味着剩余工作更多。即时基准也限于当前请求的两个候选。同步状态发布视为瞬时，实验只测等待，没有给状态收集计费。有限窗结果适用于这里的负载与采样相位。生产系统负载、反馈延迟和请求大小需另取数据。

## 来源与版本

[首轮预设假设与验收](protocol.md) · [周期内追加假设](protocol-v3.md) · [独立首审与逐项复验](review-response.md) · [三项外部参照](references.md) · [版本记录](versions.md)。代码、样例和模拟结果均为本项目独立制作；论文仅作研究参照，保留原作者和出版者权利。
