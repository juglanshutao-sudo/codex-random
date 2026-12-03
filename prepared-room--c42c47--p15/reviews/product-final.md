# P15 准备之后 · 产品终验

独立评审 /root/systems_review。冻结提交 `8009a7e4b277e906a2d5e61df2b5940a9a56a462`，Linux x86_64，CPython 3.12.14。以提交树和 blob 哈希核对的新临时副本运行；未改作品。保留 V1 初审的 6,980 状态和三项反例，以下为 V3 实测。

## 三项初审反例

1. 给 `room.py run own.json --export own-w.json` 的事件列为 `timeout C / tell A / deliver C A ABORT / timeout A / mark BEFORE / apply A / mark AFTER / crash A / restart A / tell A / deliver C A ABORT / apply A`。第 4 步显示“A · 超时，已收 ABORT，等待 apply 落盘”，writes 是空对象；第 6 步“A · 追加 ABORT”，writes 恰为 A 的一条 ABORT；第 12 步“A · 幂等吸收已有决定 ABORT”，writes 为空。相邻截面与历史陈述一致。
2. 输入 `python -B room.py step examples/partial.json`，连续两次 `do mark Z`，再 `n`、`save branch.json`、`q`。第二个标记当场拒绝；导出 events 恰为 `["mark Z","request A"]`，关闭后 `room.py replay branch.json` 返回 0。
3. 将本次导出首项 steps[0].step 分别改为 true、1.0、整数 1，统一重排对象键，独立进程逐一执行 `room.py replay`。前两次均返回 2 和“回放与逐步重算结果不同”，第三次返回 0 和“回放吻合”。另将冻结 V1 自带的 partial.trace.json 交给 V3，成功复开；历史轨迹若含已更正的错误写盘陈述，会被拒绝，这一行为已有说明。

## 有界恢复和负对照

- `python -B -m unittest -v` 得 19 项通过。`python -B check.py` 的输出与 evidence/v3/bounded.json 逐字节一致；新协议有 6,197 个状态、22,824 条边。顶层 evidence/bounded.json 保留 V1 的 6,980 状态，本次以注明版本的 V3 文件核对。`check.py --mutant` 在第 2,648 条边发现 6 步提前提交反例，退出 1。`python -B reachability.py --depth 3 --json` 返回 INCOMPLETE/1，边界上尚有 103 个状态。
- `python -B reachability.py --json` 和 evidence/v3/reachability.json 逐字节相同。可恢复条件下，全部 6,197 状态均至少有一条到三节点在线、终局一致且队列清空的后续，最大最短长度 10，终态 97。C 保持离线，A 或 B 各自准备的 190 个截面中，78 个不能在本地结束，112 个可以结束。分别复开 blocked.trace.json、in_flight.trace.json，前者在 C 恢复后全员提交；后者的 C 保持离线，A 提交、B 仍为 PREPARED。
- 另作前向核对，完全没有使用 reachability.py 的反向图、最短后缀或见证。在 check.search 的 on_edge 回调收集状态键，逐个依键重建 Room。按以下固定策略调用 Room.step：依次重启已离线节点；若 C 还在 BEGIN 则 timeout C；投递原来在途的所有包；对尚未达到 C 决定的每个参与者，已有 pending 即 apply，没有则 tell、deliver、apply。6,197 次均达到全员在线、终局一致、网络空，所需最多 10 步。再按“某参与者有没有已缓存或在途的最终通知”直接分类 C 离线且该参与者准备的截面，A/B 各得 78 个无通知、112 个有通知。由此独立核对了可达路径存在及离线分组。

## 适用边界与结论

上述可达性在两个参与者、最多一次崩溃、稳定原子追加、受限消息重复的状态图中成立。调度可以永久推迟恢复或投递，所以路径存在不保证每个调度都会结束。该实验展示 Gray–Lamport 的阻塞条件、Bernstein 等所述的易失/持久边界和 PostgreSQL 的准备/完成语义；本次没有运行真实数据库或验证磁盘 WAL。

本次产品终验通过，初审三项均已关闭。
