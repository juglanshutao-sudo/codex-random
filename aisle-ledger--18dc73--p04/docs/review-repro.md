# 独立复现与反例审查

评审任务为 `/root/review_repro`，未参与实现。在 Linux、Python 3.12.14 标准库环境从项目副本运行。核验副本与提交 `0171a35` 中的 `aisle.py`、`experiment.py`、120 条 `evidence/experiment/raw.jsonl` 均同 SHA-256，分别以 `8eb098c64a30`、`d1dea8a6bdef`、`4f5ee0780397` 开头。

```sh
python -B -m unittest -v
python -B experiment.py ../reproduced
python -B aisle.py evidence/experiment/worst-order.json > ../worst.json
python -B aisle.py examples/short-order.json --method two-opt > ../short.json
python -B aisle.py examples/unreachable.json
```

```text
Ran 4 tests in 0.011s
OK
"cases": 120
"mean_paired_improvement_pp": 7.6165093977981355
"median_cpu_ratio": 1209.041936300206
"ends_12_suboptimal_count": 6
worst [('nearest', 84), ('two-opt', 84), ('exact', 74)]
short [('two-opt', 24)]
aisle: point 1 is unreachable from depot
unreachable_exit=2
```

逐行读取原始与重跑 JSONL，仅删除 `build_cpu_ns` 和每种方法的 `cpu_ns, median_cpu_ns` 后比较两个完整对象列表。120 个实例、360 条路径及其步长、访问顺序、候选数和差距全部一致。归档的耗时比为 1219.9，本次为 1209.0，两次均通过冻结的十倍阈值。

## 独立格点最短路与反例

对已归档的 `ends / 8 / seed 212`，另写宽度优先搜索。队列状态由当前位置和按原始订单编号的已访问位集组成，直接访问四个有效相邻格，进入库位时置位。从仓门空位集出发，首次取到仓门且已访问全部八点时返回队列深度，完全独立于距离矩阵、Held–Karp 和 2-opt。原始输出如下。

```text
direct position×visited BFS: 74 steps, 46958 visited states
```

按库位规模和种子将两张地图直接配对，比对每种方法在新增横道后路程变长的项数。60 对中精确解 0 对、2-opt 0 对，最近邻出现四个反例。括号为库位数、种子、原步长、新步长。

```text
exact longer after adding aisle 0 []
nearest longer after adding aisle 4 [(8, 204, 74, 76), (8, 208, 72, 76), (8, 210, 80, 86), (12, 204, 88, 92)]
two-opt longer after adding aisle 0 []
```

横道改变贪心下一跳，路线可反而变长。该反例限制横道与启发式路长的外推。项目陈述没有作这种普遍承诺。复现与反例职责通过，三项假设在两种固定仓型、登记订单和计时定义内获得支持。本次没有发现需要修正的复现差异。
