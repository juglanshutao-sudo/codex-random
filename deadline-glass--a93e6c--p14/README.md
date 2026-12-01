# Deadline Glass

在单核实时调度练习中，找出第一个错过截止时间的**作业实例**，查看抢占前后的处理器分配，并算出它在截止前究竟还差几格。输入一份周期任务 JSON，即可比较抢占式 EDF 和显式固定优先级（FP），导出能逐时刻查询的轨迹。当前版本 V3，兼容 V1 的轨迹格式。Python 3.10+，仅标准库；开发及复验环境为 Python 3.12.14 / Linux。

## 用一组作业追问一次失约

在项目目录执行：

```sh
python3 -B glass.py compare examples/uppsala.json
python3 -B glass.py run examples/uppsala.json --policy fp --horizon 9 --out fp.json
python3 -B glass.py replay fp.json --from 5 --to 8
python3 -B glass.py at fp.json 7
python3 -B glass.py audit fp.json
python3 -B glass.py explain fp.json
python3 -B glass.py jobs fp.json --task B
```

A 每 5 格请求 2 格，B 每 7 格请求 4 格，两者的相对截止等于周期。两种策略第一次在 **5** 分岔。EDF 继续执行截止为 7 的 B#1，FP 则抢占它去执行高优先级的 A#2。

| B#1 的证据 | EDF | FP（A 优先） |
|---|---:|---:|
| 到时刻 5，已取得的 CPU 格数 | 3 | 3 |
| 完成时刻 / 响应时间 | 6 / 6 | 8 / 8 |
| 时刻 7，作业的欠账 | 0 | 1 |
| 一整个 35 格观察窗的首次失约 | 未观察到 | 7，B#1 |

在 FP 的 `explain` 账单里，区间 [0,7) 被 A#1、B#1、A#2 分别占用 2、3、2 格，合计 7。B#1 需要 4 格，所以截止时还欠 1；它在 [7,8) 补完。运行到 9 时，另一个实例 B#2 已释放并开始执行，还剩 3 格，最终响应未知。可以直接查询仓库中附带的 [9 格轨迹](evidence/uppsala-fp-h9.json)。

## 配置与约定

| 字段 | 单位或含义 |
|---|---|
| `horizon` | 正整数 H。分配 CPU 的区间为 [0,H)，记录 H 上的完成与截止。 |
| `tasks[].id` | 唯一的 1–48 位字母、数字、下划线或连字符。实例编号从 1 开始。 |
| `execution` | 每次释放的执行需求 C，正整数。 |
| `period` | 两次释放间隔 T，正整数。 |
| `deadline` | 每个作业的相对截止 D，正整数。绝对截止为释放时刻加 D，支持 D 小于、等于或大于 T。 |
| `priority` | 非负整数，FP 下越小越优先。要试速率单调（RM），自行按周期从短到长赋优先级。EDF 会忽略此字段。 |
| `offset` | 可选的首次释放时刻，默认 0。可大于 H。 |

各字段使用同一时间单位。含 2.1 秒的题可选 0.1 秒为 1 格，把所有时间乘 10。H 上的释放属于下一观察窗。执行超出截止的作业持续参与调度，同任务的多个实例分别记账。每次仿真从空系统开始，支持至多 20,000 次释放。假设单处理器、作业独立且始终可抢占、切换成本为零。

**同刻规则。** 先结算 [上个事件,t) 的执行和完成，再判断截止，接着加入新释放的作业，最后选择下一段。恰好在截止时完成算按时。EDF 取最早绝对截止，FP 取最小优先级数；主键相同取先释放者，仍同级按任务名的 Unicode 码点序。同一时刻多个失约会同时列出。

## 查轨迹

| 命令 | 回答的问题 |
|---|---|
| `compare scenario.json [--horizon H]` | 用相同输入分别运行两策略，显示观察窗内的首失约、各任务最大已完成响应和最早不同调度。 |
| `run scenario.json --policy edf\|fp [--out trace.json]` | 产生摘要，按需原子创建 JSON。已有文件会保留；显式加 `--replace` 可覆盖目标轨迹。输入情景始终受保护。 |
| `replay trace.json --from L --to R` | 显示 [L,R] 内事件及与 [L,R) 相交的执行片段。 |
| `at trace.json t` | 快进到 t，查看事件结算后的运行作业和按调度顺序排列的就绪作业、欠账、比较键。t=H 时只列窗口末的待处理作业。 |
| `explain trace.json [--job 'A#2']` | 输出某个实例到完成、截止或窗口末三者最早时刻的 CPU 分配及最终响应。默认调查首失约组中按名称排序的第一个。 |
| `audit trace.json [--job ID]` | 展开首次失约组中的一个实例，显示其等待期间每一段的获选理由和算式，复算同一作业在另一策略下的欠账与响应。 |
| `jobs trace.json [--task A]` | 列出全部或单个任务的释放、绝对截止、完成、响应、剩余工作与截止时欠账。“—”代表尚未完成或没有观察到失约，按列解读。 |

[任意截止/积压示例](examples/backlog.json) 允许旧实例延续到后续周期。[德累斯顿课题](examples/dresden.json) 在 12 格中涵盖三个周期任务。可编辑副本，保持其他参数不变，对照改变执行量后的轨迹。JSON 轨迹带有原始输入、策略、版本、事件、连续区间与每个实例；读入时重算检查内容，后续查询取自保存的记录。单个有限窗口作业全都按时只说明该窗口的观测。

## 截止时缺了时间，还是策略把时间给了别的作业？

```sh
python3 -B glass.py audit evidence/review-fp-h13.json
python3 -B glass.py pressure examples/review-offsets.json --through 4
python3 -B glass.py pressure examples/review-offsets.json
python3 -B glass.py pressure examples/review-offsets.json --interval 1 4
```

评审例中，FP 在 4 让 α#1 欠下 2 格。观察 [1,4) 的 CPU，A#1 占 2 格、B#1 占 1 格，两者的固定优先级都高于 α#1。EDF 在相同输入上让 α#1 于 3 完成。只考察截止不晚于 4 的作业，每个区间里的必须执行量都能装进单核时间。把界限放到 5，出现首个**与策略无关的容量缺口**：[0,5) 内 A#1、B#1、α#1 的需求加起来是 7，只有 5 格可用。任何调度都至少欠下 2 格；具体哪个作业欠多少由策略决定。

`pressure` 对给定释放相位和截止进行区间计数。只有释放不早于左端、截止不晚于右端的作业才贡献完整需求。自动扫描选择最早出现超载的截止，在同一截止选缺口最大、再选最晚起点的区间；`--interval A B` 可指定一个区间手工复核。单个区间有余量仅描述这个区间，`--through B` 则检查截止不晚于 B 的所有候选。

## 一项任务每次最多能请求几格？

```sh
python3 -B glass.py budget examples/dresden.json --task T3
python3 -B glass.py budget examples/dresden-thirds.json --task T3
```

`budget` 固定其他任务与释放相位，返回通过有限窗口全部区间需求不等式的最大整数执行量，并给出再加 1 格时首个失败区间。原题以 1 秒为格时，T3 上界为 1；改用每格 1/3 秒、同步放大周期、截止、执行时间和 H 后，上界是 4 格（4/3 秒）。尝试 5 格时，[0,36) 需要 39 格。该输出只约束指定的工作需求与窗口。固定优先级依然可能在某个更小的执行量下错过截止，可用 `run` 对照。

若其他任务本身已出现过载，命令会报告将待选任务执行量降至零的见证。若其他任务未过载且待选任务在窗口内没有截止，报告该窗口没有给出有限上界。支持 `--through t` 缩短扫描。

## 复验

```sh
./verify.sh
```

脚本复算两道公开课题，运行 18 项测试。500 个情景 × 两种策略逐格对照，另有 180 组情景穷举整数区间端点、各任务执行预算，并对照独立的 EDF 逐格首失约时间。它还验证同刻事件、超载延续、十亿格稀疏时间、20,000 次释放、两个并发导出的保护、已保存的 V1/V2 轨迹及审计账目的回读。

[当前复验记录](evidence/v3-verification.txt) · [V2/V3 改进与推导](docs/iterations.md) · [独立 V1 评审](docs/reviews/independent-v1.md) · [历史 V1 记录](evidence/verification.txt) · [V0 小试](evidence/v0.txt) · [需求与来源](docs/charter.md) · [原调度器验证方法](docs/validation.md)
