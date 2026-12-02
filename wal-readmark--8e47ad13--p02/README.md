# wal-readmark

同一份 SQLite 数据库上，两个读者分别看见计数器的第 1 和第 65 个版本。写端继续提交到第 129 个版本。这时先结束哪一个读事务，会改变下一次检查点能回填多少帧？

在本机的三次配对实验中，先结束旧读者，已回填帧均由 1 增至 65；先结束新读者，回填仍停在 1。两者都退出后，PASSIVE 已回填全部 129 帧，WAL 文件仍有 531,512 字节。随后的 TRUNCATE 将文件降至 0 字节。三个假设在声明范围内获得支持，原始计数与全部 1,161 个提交耗时均可重新计算。[原始数据](evidence/default.json)

| 观测点 | 先释放旧读者，已回填/有效帧 | 先释放新读者，已回填/有效帧 | 无长读者对照，已回填/有效帧 |
|---|---:|---:|---:|
| 第一次 PASSIVE | 1/129 | 1/129 | 129/129 |
| 释放第一名读者后 PASSIVE | 65/129 | 1/129 | 129/129 |
| 释放第二名读者后 PASSIVE | 129/129 | 129/129 | 129/129 |
| TRUNCATE | 0/0 | 0/0 | 0/0 |

## 复现

需要 Python 3.10+ 和支持 WAL 的内置 sqlite3，使用本机可写文件系统。以下命令从项目目录执行。每轮创建独立临时数据库，结束后自动清理。可用 `--temp-parent` 指定文件系统。

```sh
./verify.sh
python3 wal_readmark.py report evidence/default.json
python3 wal_readmark.py run --repeats 3 --spacing 64 > /tmp/my-readmarks.json
python3 wal_readmark.py report /tmp/my-readmarks.json
```

`spacing` 为两个读快照之间及第二个快照之后各自的提交次数。默认 64 对应 129 次等长单行写入。表中的 A/B 是未关闭读事务可见的数据版本，latest 是写端看到的最新版本；空位表示该事务已经释放。no-reader 在同一时间点各做一次自动提交 SELECT，随后一直保持连接打开。`busy=0` 仍可伴随积压；pending 等于同次 PASSIVE 返回的 log 减去 backfilled。WAL bytes 是检查点返回后、写连接仍打开时的文件长度。它包含 WAL 头部与帧头。

## 可证伪设计

假设在正式双读者测量前记录。相同 SQLite 库、4096 字节页、FULL 同步、单写者，关闭自动检查点；三条分支使用全新数据库，分支顺序随轮次轮转。初始化并截断日志后，写一条已提交记录才取得首个快照。两次获取均实际读取并取出结果。最后一次更新和 TRUNCATE 之间暂停写入。每次 PASSIVE 都是会改变回填进度的操作，三组在相同位置调用。

- **H1** 对比首次释放前后的累计回填帧。先释放较新 B，差应为零且仍有积压；先释放较旧 A，差应为正且仍有积压。任一轮违背即反驳对应预测。
- **H2** 两读者均释放后，PASSIVE 应追平且物理 WAL 仍占空间。随后的 TRUNCATE 应成功并返回两个零帧数，文件长度应为零。任一条件失败即反驳。
- **H3** 无长读者的对照在每次 PASSIVE 后都应无积压。另以只执行 BEGIN、尚未 SELECT 的连接作边界测试，它的首次 SELECT 可看见更新后的数据。

每次 COMMIT 的 `perf_counter_ns` 差值保存在 commit_ns 中（依次对应版本 1 至 129）。计时覆盖 COMMIT 调用，不含 UPDATE、BEGIN 或单独触发的检查点。报告按轮次输出最近秩 p50/p99，单位微秒。释放次序在写入结束后才生效，同一写入期间两种有读者分支的处理相同。当前耗时仅刻画这次 Linux 临时目录上的本机采样，无法估计生产盘的耐久性或其他工作负载的性能。

## 参照与差距

| 实际查阅的资料 | 实验借用的能力 | 本次覆盖的边界 |
|---|---|---|
| [SQLite WAL 工作原理](https://sqlite.org/wal.html) | 读者维持自己的快照，写者可以继续追加版本 | 以三个连接和相反释放顺序测量；生产中的进程调度和并发写竞争另需实验 |
| [SQLite 检查点 API](https://sqlite.org/c3ref/wal_checkpoint_v2.html) | 区分累计回填帧、有效帧和实际截断 | V1 测 PASSIVE 和 TRUNCATE，V3 实测四种模式在零等待时的返回值；等待时长超出本实验范围 |
| [Litestream 的工作原理](https://litestream.io/how-it-works/) | 真实复制系统会持有读事务以协调 WAL 生命周期 | 查阅其设计；测量均来自实际 SQLite，本项目未运行 Litestream 或测量复制延迟 |

工具为 Python 标准库 sqlite3、unittest 和本地 SQLite。三份一手文档作为方法参照，源码、探针和本地合成数据均由本项目生成。

## 同一页已经回填，为什么还不能缩小文件？

扩展实验用八个独立的新库，交叉比较四种检查点与“取快照后是否再写一次”。读者读完但事务仍持有快照，写端的 busy timeout 为零。若没有后续写入，FULL 返回成功，RESTART 与 TRUNCATE 则返回 busy，此时三者都报告 1/1 帧已回填。若写端追加新版本，PASSIVE 返回成功且仅回填 1/2 帧，其他三种模式均返回 busy。释放读事务后，四种模式都成功，只有 TRUNCATE 当即把文件长度清零。逐格重做可运行 `python3 checkpoint_modes.py`。[八组观测](evidence/modes.json)

## 阶段归属与复验入口

| 阶段 | 实施与交接 | 如何复验 |
|---|---|---|
| V0、V1 | 原作者 `/root/p02` 完成探针、释放顺序实验与基线，交由三位独立评审检查。V1 受审提交 `af39ec08`。 | 运行 `python3 probe.py`，按上文的 run 和 report 命令重做三分支实验。 |
| V2 | `/root/research_l` 发现缺失帧数的 SQLite 哨兵值可误计为支持。主智能体 `/root` 在 `e1555776` 修正报告输入校验。三份评审记录均包含 V2 复验。 | 运行 `python3 -m unittest test_readmark.ReadMarkTests.test_invalid_checkpoint_cannot_support_prediction`；问题与已有工作评审还记录了有效反驳如何让 H3 从 3/3 降至 2/3。 |
| V3 | 主智能体 `/root` 在 `1b8c98f9` 增加四种检查点模式的八组实测。问题与已有工作、方法与实现两份评审记录覆盖该扩展。 | 运行 `python3 checkpoint_modes.py` 查看十六次调用结果。`./verify.sh` 同时重跑六项测试、V0 探针及八组 V3 条件，并与留档逐项对照。 |

三项预注册假设适用于已取得不同 WAL 快照的双读者主实验及其无长读者对照。V3 另行检验回填和释放文件所需的条件。原作者交接后另用两个读者同时读取版本 1：若取得快照前已经 FULL 回填，两个读事务仍打开时 TRUNCATE 即成功；若先取得快照，须结束两个读事务才可截断。两组都使用 4096 字节页和零等待，读者读到的行值相同。

[阶段记录](STAGES.md) · [问题与已有工作评审](reviews/research_l.md) · [方法与实现评审](reviews/research_m.md) · [复现与反例评审](reviews/research_r.md)
