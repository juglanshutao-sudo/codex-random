# 已经写下的 COMMIT，为什么还要等？

先遮住下面表格的“网络”一列。这两次执行中，A 投了 YES，协调者 C 已经写下 COMMIT，随即宕机。A 超时后检查磁盘，两次都只看到 PREPARED。现在让 C 持续离线，A 能完成吗？

| C 宕机时的切面 | A 的磁盘 | 网络 | 实际运行结果 |
|---|---|---|---|
| 写决定后，尚未通知 A | PREPARED | 空 | A 连续两次超时，磁盘仍为 PREPARED。恢复 C 后重发决定，A、B 均提交 |
| 已向 A 发决定，A 尚未收到 | PREPARED | 一封 C → A 的 COMMIT | C 持续离线。投递这封消息，再执行 `apply A`，A 的磁盘新增 COMMIT。B 仍在等待 |

第一行的等待可以持续任意久。对 A 执行一次 `timeout A` 后，磁盘、内存和在途消息与执行前完全相同，观察器只多记录了一次超时。第二行中，原来已经发出的通知跨越了 C 的故障。重新打开这两份保存的实际运行结果：

```sh
python3 -B room.py replay evidence/v3/blocked.trace.json
python3 -B room.py replay evidence/v3/in_flight.trace.json
```

若想留在第一个等待点，运行 `python3 -B room.py step examples/permanent-wait.json`，输入 `all`、`show A`。继续键入 `do timeout A` 可再试一次，输入 `q` 退出。

## 这个现象出现在多少个可达状态里？

```sh
python3 -B reachability.py
```

在本项目的双参与者、至多一次宕机、限制重复包的模型里，枚举只找到 6,197 个不同协议状态。固定 C 持续离线，另选 A 已准备的 190 个状态，从每个状态搜索能使 A 写终局的所有后续动作。

| C 宕机前的最后持久记录 | A 可完成 | A 无法完成 |
|---|---:|---:|
| BEGIN | 0 | 22 |
| ABORT | 104 | 52 |
| COMMIT | 8 | 4 |
| 合计 | **112** | **78** |

表中 A 可完成的截面已有可投递或待应用的最终决定。反过来，若允许故障节点恢复、允许安排超时与重发、并停止制造新故障，6,197 个状态**各自至少有一条**路径能达到全员在线、决定一致、网络清空的终局。每个状态选最短路径，其中最长为 10 步。一直推迟投递的调度仍可能使节点等待。[分组计数与最短见证](evidence/v3/reachability.json)

## 单看 A 能猜出全局决定吗？

上面两次 C 的决定都是 COMMIT。另一个实验只移动 C 崩溃相对落盘的时机。A 看到的全部事件、磁盘和内存逐项相等，C 重启后却分别带来 COMMIT 或 ABORT。运行程序即可核对完整投影。

```sh
python3 -B room.py witness
```

Gray 与 Lamport 描述了传统两阶段提交在协调者失效时可能阻塞。本实验将“故障保持时有没有路径”和“允许恢复后有没有路径”分别计算。真实 PostgreSQL 没有参与上述实验，PREPARE TRANSACTION 和 COMMIT PREPARED 提供语义上的参照。[论文摘要](https://arxiv.org/abs/cs/0408036) · [PostgreSQL 18](https://www.postgresql.org/docs/18/two-phase.html) · [完整方法与边界](EXPERIMENT.md)
