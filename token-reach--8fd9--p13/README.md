# 变迁可达簿

两台设备分别拿到了对方在等的锁。这个局面能从初始状态发生吗？把库所、初始令牌和加权变迁写成 JSON，变迁可达簿会给出最短触发序列，并逐步列出每个库所剩下的令牌。适用于学习离散系统、检查手绘可达图的人。

![两台设备反序申请锁的可达图，双圈节点是双方都在等待的死锁标识](evidence/locks.svg)

## 复现一次死锁

进入本项目目录。需要 Python 3.9 或更高版本，只使用标准库。下面的命令会在当前目录生成两个导出文件。

```sh
python3 -m tokenreach explore examples/locks.json --json report.json --dot graph.dot
python3 -m tokenreach replay report.json
python3 -m tokenreach step examples/locks.json a_get_x b_get_y
python3 -m tokenreach restore report.json > restored.json
```

完整图有 4 个标识和 6 条触发边。最短见证为 `a_get_x → b_get_y`，末端两把锁都被占用，两个等待库所各有 1 个令牌。`step` 列出每个候选变迁缺少的令牌，方便对照模型定位等待原因。DOT 中双圈表示没有任何使能变迁，虚线指向被预算排除的后继。可选安装 Graphviz，用 `dot -Tsvg graph.dot -o graph.svg` 生成矢量图。[示例运行输出](evidence/locks-session.txt) · [可还原的报告](evidence/locks-report.json)

## 自己做两个练习

| 模型 | 操作 | 可以核对的结果 |
| --- | --- | --- |
| 三槽缓冲区 | 生产者一次生产一件，消费者一次取两件。先连续生产两次，再用 `step` 查看下一步。 | 此时两种变迁均可触发，任意标识都满足 `free + stock = 3`，完整图 4 点 5 边。 |
| 双工位交付 | 检查与封装独立，交付必须等待二者完成。交换前两步的顺序。 | 两种交错到达同一个标识，完整图 5 点 5 边。交付后的终态没有后续动作，按 Petri 网定义也属于死锁标识。 |

```sh
python3 -m tokenreach step examples/buffer.json produce produce
python3 -m tokenreach explore examples/buffer.json --target '{"stock":3}'
python3 -m tokenreach explore examples/buffer.json --max-states 2
python3 -m tokenreach explore examples/parallel.json --target '{"delivered":1}'
python3 -m tokenreach step examples/parallel.json seal inspect ship
```

目标是精确标识。查询中省略的库所取零，因此 `{"stock":3}` 在示例中表示三个库存和零个空槽。使用 `--json FILE` 保留报告后，可通过 `replay FILE --kind target` 核对目标见证。[练习运行输出](evidence/buffer-session.txt)

## 写一张网

```json
{
  "name": "装箱",
  "places": ["parts", "boxes"],
  "initial": {"parts": 4},
  "capacity": {"boxes": 3},
  "transitions": [
    {"id": "pack", "take": {"parts": 2}, "put": {"boxes": 1}}
  ]
}
```

`places` 定义了标识向量中各项的顺序，库所名需唯一。`initial` 和可选 `capacity` 取非负整数。缺省初始令牌数为零，缺省容量为无限。变迁名在 `transitions` 内唯一，输入弧 `take` 与输出弧 `put` 的权重均为正整数；没有弧时写 `{}`。工具拒绝重复 JSON 键、未知字段、布尔权重和超容量的初始或目标标识。

一次触发先检查所有输入权重，随后原子地计算每个库所的“当前量 − 消耗量 + 产出量”。若结果超过某个库所的容量，该变迁在此处禁用。输入与输出可以同时涉及同一库所。空输入可以发放令牌，空输入和空输出共同构成始终可触发的自环。

## 怎样读结论

| 报告字段 | 可据此判断的内容 |
| --- | --- |
| `complete: true` | 已纳入的全部标识对所有使能后继闭合，初始标识可达的图已穷尽。 |
| `found` | 有已重放的见证，步数最少。同长时按文件中的变迁次序选一条。 |
| `absent` | 完整图中不存在对应的死锁或精确目标。 |
| `unknown` | 搜索省略了至少一个后继，已纳入的标识中尚未发现见证。可提高预算重跑。 |

`--max-states` 默认为 10000，至少为 1，初始标识占一位。`--max-depth` 可取 0，默认不设深度限制。两个上限只限制新标识的纳入，已经纳入的状态间的边始终保留。即使预算恰好用尽，可达图仍可能已经闭合。每个节点都检查全部变迁，报告分别记录因深度和数量而省略的触发边数，两项同时命中时归入深度。省略的边可能通向同一个后继。

报告使用 `tokenreach/1` 格式。`model` 保存输入模型，`query` 保存目标和预算，`nodes` 存放标识、深度、死锁标记及省略计数，`edges` 存放有标签的边，`witness` 存放触发名序列和含初始状态的完整标识序列。每次 `replay` 从报告中的模型重新计算每个中间标识与末端性质。最短性来自生成器的分层搜索。保存的模型或查询若被同时修改，重放的对象也随之改变。

命令成功完成时返回 0（包括分析结果为未知），输入、写入或见证校验出错时返回 2。JSON 和 DOT 路径相同时拒绝导出。重复使用同一输出路径会替换旧文件。

## 实现和复验

```sh
python3 -Bm unittest discover -s tests -v
python3 -B workload.py
```

加权网引擎和搜索位于 `tokenreach/`，可手算的输入位于 `examples/`，独立有限状态空间对照位于 `tests/test_oracle.py`。工作量脚本测量 6、9、12 个独立双位工位，核对组合公式以及最短路径。显式图的规模可能随并行工位数指数增长，内存还需容纳已经记录的全部边。无限源变迁等模型只在搜索闭合时给出穷尽结论。当前范围为无时间、无色的库所/变迁网和可选硬容量。[验证输出](evidence/v1-tests.txt) · [工作量原始记录](evidence/workload.json)

负责人为 P13 项目负责人 `/root/p13`。需求来源、三项工具参照、实现取舍和分阶段结果见下列记录。[需求与参照](docs/references.md) · [研发记录](docs/history.md)

## 给收到的见证独立验最短

```sh
python3 -m tokenreach replay report.json --shortest
python3 -m tokenreach explore examples/buffer.json --target '{"stock":3}' --json target-report.json
python3 -m tokenreach replay target-report.json --kind target --shortest --max-states 20000
```

普通重放证明路径合法、末端满足性质。`--shortest` 还从输入模型单独检查所有更浅的状态层。返回 0 表示已证最短，2 表示路径或输入有误，或找到了更短见证（打印替代路线），3 表示路径合法但审计预算用尽。审计默认最多纳入 10000 个不同标识，可独立调整。例中两步可证最短，先申请、归还再走原路的四步序列可合法重放，但会被审计找出两步替代路线。[示例结果](evidence/v2-audit.txt)

## 从一个标识出发，死锁一定会发生吗？

```sh
python3 -m tokenreach basin examples/sorter.json --list --json sorter-basin.json
python3 -m tokenreach check-basin sorter-basin.json
python3 -m tokenreach basin examples/sorter.json --max-depth 1 --list
python3 -m tokenreach basin examples/sorter.json --at 2
```

分拣带的入口有两条路。把物件送入回流线后，`recirculate` 可以反复触发；把物件送入卡件位后，只能触发急停。完整图中，入口可避免死锁，回流线死锁不可达，卡件位和已经停机的标识均为必然死锁。把搜索限制到一层时，入口的分类变为未知，但回流线仍然确定安全。用 `--list` 找到节点编号，再用相同模型和预算加 `--at 编号`，即可切换证据的起点。[可复验的分拣带报告](evidence/sorter-basin.json) · [命令输出](evidence/v3-demo.txt)

| 区域分类 | 对从该标识出发的执行的保证 |
| --- | --- |
| `inevitable` 必然死锁 | 每条极大执行都会到达一个无使能变迁的标识，已死锁的起点也归入此类。 |
| `escapable` 可避免死锁 | 至少一条执行到达死锁，另有一条执行可无限延续。工具给出死锁路径、进入循环的前缀及可重复的非空循环。 |
| `safe` 死锁不可达 | 从这里能到达的区域已经闭合，并且其中没有死锁。 |
| `unknown` 未知 | 能到达搜索边界，现有图尚不足以确定前三类中的哪一类。已证实的死锁路径或循环仍可查看。 |

极大执行指无限触发序列，或在没有使能变迁处结束的有限序列。分析允许任意使能变迁被选中，没有附加公平调度假设。运行中人为暂停与“必然死锁”无关。报告为每个标识保存 `can_deadlock`、`can_run_forever`（真、假、未知）和 `can_reach_cut`。一个标识既有死锁路径又有循环证明，即使全图截断，也能判定为可避免死锁。`check-basin` 依据报告内的模型重新计算使能、边、最短深度、截断数和分类，并重放所选起点的死锁路径和非空循环。报告中的输入模型是这项核对的信任起点。

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P13/)

本目录的程序由本批次编写。当前仓库未为本项目的原创代码指定单独的开源许可证。项目所用资料与第三方工具的出处见[来源说明](docs/references.md)。
