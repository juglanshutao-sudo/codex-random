# 准备之后 · Prepared Room

A 已经把 YES 交给协调者。现在 C 掉线，A 的日志只有一行 `PREPARED`。如果再等十分钟，A 可以自行回滚吗？在这个离线的两阶段提交实验室里，可以停在这行记录上，分别跑完两条后续轨迹，查看同一次本地超时对应哪两种全局决定。

打开 [实验演示：已经写下的 COMMIT，为什么还要等？](DEMO.md) 可直接查看真实运行截面和可重放路径。

需要 Python 3.9+，使用标准库。从本目录运行。一轮模拟包含一个事务、一个协调者 C、两到三个参与者。脚本和已有回放可直接打开为 UTF-8 JSON。

```sh
python3 -B room.py run examples/partial.json
python3 -B room.py step examples/partial.json
python3 -B room.py witness
python3 -B reachability.py
python3 -B room.py replay evidence/partial.trace.json
```

## 第一堂实验 · 恢复能相信什么

先运行第一条命令，在第 19 步 `WAIT` 停留片刻。运维者能看到整张表。请遮住 C 和 A 两行，只看 B 的日志，再判断 B 是否能安全地写 COMMIT。

| 第 19 步的磁盘 | 恢复时能从这台机器知道什么 |
|---|---|
| C · BEGIN → COMMIT | 全局决定已持久化。重启后可以重新通知 B。 |
| A · PREPARED → COMMIT | A 已经执行提交。它不会因 C 离线撤销提交。 |
| B · PREPARED | B 承诺可以提交，仍须等待权威决定。此时查询包在网络里。 |

第 20–26 步恢复 C、投递查询、重发两次 COMMIT。B 的磁盘只增加一条记录。再运行 `witness`。它逐项比较 A 的磁盘、易失变量、在线状态和完整本地事件顺序。终局也会显示。可以直接修改两份 `examples/witness-*.json`，把 `crash C` 在 `decide` 两侧移动以复验。若移动使后续命令失效，程序会报告具体步号。

### 从单步实验分叉

进入 `step` 后按三次回车。此时 A 刚写入 PREPARED，YES 还没有发出。依次键入：

```text
show A
do crash A
do restart A
show A
all
```

比较两次 `show A` 的 `invited` 与 `log`。重启会清空前者，后者让原脚本下一步仍可安全发票。`n` 或回车走一步，`all` 执行后续，`do 事件` 显式插入一步，`show` 看全局，`show 节点` 只看本地，`q` 退出。`save 文件名` 保存已执行的前缀和人工插入的命令。重复观察点会在接受前被拒绝，步号保持不变。保存时要求新路径。批量运行也可导出，例如：

```sh
python3 -B room.py run examples/refusal.json --export my-refusal.trace.json
python3 -B room.py replay my-refusal.trace.json
```

回放含原始场景、每步效果与实际新增的持久记录（writes）、标记快照和最后状态。空的 writes 表示磁盘没有追加。复开会重新执行并比较全部内容。此功能检查可重现性。编辑场景时应保存或复制场景 JSON，再用 `run` 执行。修改已导出回放中的记录会触发不一致报告。

## 场景与调度语言

| 可编辑场景 | 想观察的切口 |
|---|---|
| [partial](examples/partial.json) | C 在部分广播后离线，B 重启并查询，重复通知只落盘一次 |
| [witness-commit](examples/witness-commit.json) / [witness-abort](examples/witness-abort.json) | C 决定落盘前后分别宕机，A 的等待历史相同 |
| [refusal](examples/refusal.json) | B 的本地 NO 先写 ABORT，协调者持久中止并通知 A |
| [three](examples/three.json) | 三方全部投 YES，最终决定按 A、D、B 的顺序投递 |
| [crash-before-vote](examples/crash-before-vote.json) | B 收到请求但未投票便宕机，恢复时可中止 |
| [delayed](examples/delayed.json) | 旧事务包被忽略。本事务先收到决定，再于落盘前宕机 |
| [pending-abort](examples/pending-abort.json) | ABORT 已进入内存；超时和真正的决定落盘各占一步 |
| [permanent-wait](examples/permanent-wait.json) | C 持续离线，A 两次超时后仍在等待 |
| [recovery-blocked](examples/recovery-blocked.json) / [recovery-in_flight](examples/recovery-in_flight.json) | 相同全局 COMMIT 在两种不同截面分别需要重启、或仅须投递 |

每个 JSON 的 `participants` 里列出 2–3 个互异节点，保留名字 C 给协调者。`tx` 是本轮事务身份。`events` 是有序命令数组。下面的 P 表示该轮参与者名。

| 命令 | 本步效果 |
|---|---|
| `request P` / `deliver C P PREPARE` | C 发出、P 收到准备请求，两步之间可插入宕机 |
| `vote P YES` 或 `vote P NO` | P 原子追加 PREPARED 或 ABORT |
| `ballot P` / `deliver P C YES` 或 `deliver P C NO` | 按 P 的持久记录发票；C 把收到的票暂存在内存 |
| `decide` | 已收 NO 即写 ABORT，全员 YES 才可写 COMMIT，票不足则拒绝此步 |
| `tell P` / `deliver C P COMMIT` 或 `deliver C P ABORT` / `apply P` | 按 C 的持久决定发送、P 接收至内存、P 落盘。重复到达已执行决定可直接吸收。对已有终局再 apply 也只报告幂等吸收 |
| `crash 节点` / `restart 节点` | 清空该节点易失状态；重启回放本地持久记录 |
| `timeout 节点` | C 未决定或 P 未准备时可中止；有待应用决定时保留至 apply；已准备 P 继续等待；终局保持 |
| `query P` / `deliver P C QUERY` | 已准备 P 请求决定。C 收到查询后可用 `tell P` 回答，也可主动重发 |
| `old 旧事务 源 目的 类型` / `deliver 源 目的 类型 旧事务` | 声明一个其他事务的迟到包并投递，接收端按事务身份过滤 |
| `mark 名称` | 记录全局观察截面，对各节点不可见。场景中观察点名称需唯一 |

## 故障模型

稳定存储采用事务范围内的原子追加。C 的 BEGIN 与参与者名单在场景初始化时已知，事务身份由每条消息携带。节点不能伪造当前事务的消息。进程崩溃不会破坏日志或网络中的包。包可以任意延迟、乱序；重发同一决定可产生相同包的多个副本。接收者掉线时，投递操作失败，包仍在网络。对同一个包队列上的同类包，每次只取一份。刻意不投递即可模拟无限期等待。

协调者的收票缓存、参与者的邀请标记及收到但尚未落盘的决定都是易失状态。重启 C 见终局便沿用，否则原子追加 ABORT。P 尚无承诺时重启可写 ABORT，若日志是 PREPARED 就继续等待。已终结的 P 保持原决定。`history` 是实验记录器保留的本地可见事件投影，节点恢复算法只读取自身磁盘。所有外部故障、超时、重试和消息投递均由事件触发，没有时钟、后台线程或真实数据库。没有签名、磁盘损坏、动态成员、永久遗忘决定或多个并发事务。

## 复现实验与资料

[实验笔记与阶段记录](EXPERIMENT.md) 描述先验、枚举边界、错误基线、反例和原始数据。运行：

```sh
python3 -B experiments/test_v0.py
python3 -B -m unittest -v
python3 -B check.py
python3 -B check.py --mutant
```

最后一条刻意注入“第一张 YES 就提交”的基线，找到反例时退出码为 1。其余命令成功时退出码为 0。

### 三份参照的具体能力与差距

以下资料于 2026-12-03 查阅。前两项通过公开网页和章节 PDF，第三项通过 Python HTTP 直接读取官方第 18 版文档。

| 来源 | 直接观察 | 本项目能复验的差距 |
|---|---|---|
| [Gray 与 Lamport，Consensus on Transaction Commit](https://www.microsoft.com/en-us/research/publication/consensus-on-transaction-commit/) | 作者介绍比较传统 2PC 与 Paxos Commit，并列出 TLA+ 规约 | 本模型专注单协调者失效。运行 `witness` 查看两条阻塞历史；无 Paxos 副本或容错选主 |
| [Bernstein、Hadzilacos、Goodman，第 7 章 Distributed Recovery](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/05/chapter7.pdf) | 7.1、7.2 讨论分布式一致终止、部分故障，以及节点失效后易失内存被清空 | 用 `delayed.json` 在决定抵达与落盘之间崩溃，可核对重启后的空缓存。模型只保留一次事务的日志，未实现数据页和锁恢复 |
| [PostgreSQL 18，Two-Phase Transactions](https://www.postgresql.org/docs/18/two-phase.html) | 文档列出 PREPARE TRANSACTION、COMMIT PREPARED、ROLLBACK PREPARED，说明准备事务可跨原会话完成 | `vote P YES` 与 `apply P` 模拟学习者可见的准备和结束边界。真实 SQL、WAL、锁及外部事务管理器不在模拟范围 |

教材和 PostgreSQL 文档直接展示了学习需要区分的操作边界。关于学习者易混淆“本地承诺”和“全局决定”的判断是教学设计推断。场景与轨迹都是项目原创的合成实验数据，未使用生产日志、私有数据或访谈。与同批说明中列出的 Journal Kiln（单节点帧恢复）、Quorum Map（静态法定集合）相比，本实验输出多个节点的观测前缀和消息调度。源码、场景和本项目生成的数据采用 [MIT 许可](LICENSE)。外部参考保持原许可，未随项目分发。

[V3 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
