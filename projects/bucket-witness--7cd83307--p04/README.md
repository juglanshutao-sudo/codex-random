# Bucket Witness · 桶位见证

两选一哈希表报告插入失败时，研究者可以保留键的候选桶与到达顺序，在这里检验失败当天的前缀是否还有合法摆法。工具同时给出整个输入的最大可放置数、具体布局和不足的槽位。运行需要 Python 3.10+ 标准库，复现环境为 CPython 3.12.14。

## 从一个失败开始

在本项目目录执行：

```sh
python3 -B witness.py inspect examples/mixed.json --budget 1 --seed 1
```

该输入宽度为 2。第 4 个键（编号 3）碰到两个已占用的桶，踢出一次后耗尽预算。旧表回滚到三个已提交键。此时四个键的合法位置依次是右 0、左 0、右 1、左 1。第 5 个键抵达后，五个键仅能访问四个槽，至少要换走一个键。两种诊断分别在 `failed_prefix_oracle` 和 `full_graph` 中。完整结果见 [mixed.json](evidence/mixed.json)。

输入是 `{"width": 2, "pairs": [[0,0],[0,1],[1,1],[1,1]]}`。每个内层数组分别是左、右表本地编号，范围从 0 到 width−1。键的编号是数组下标，重复候选对代表不同键。输出统一用全局槽号，左表为 0…width−1，右表为 width…2×width−1。每个 layout 按键排列，null 表示此键未放置。inspect 也接受标准输入 `-`；语法或索引错误的退出码为 2，合法问题实例无论是否可行均返回 0。

| 要查询的事实 | JSON 字段 |
|---|---|
| 此次停止的直接原因 | decision 与 walk.first_failed_key |
| 哪些移动只发生在失败尝试中 | walk.failed_attempt.steps，按时间排列 |
| 最多可以留下多少键 | full_graph.maximum_placed 与 layout |
| 哪组键共同要求了过少的桶位 | hall_obstructions 中的 keys、slots 与 deficit |
| 从另一个候选槽做最短搬移是否成功 | augment.completed、max_depth 与 layout |

## 实验结果

![固定的 128 个图流上，四个预算漏掉的可行图比例，以及固定预算 2 的失败前缀和完整图差异](evidence/load-curves.svg)

负载 50% 时，128 个图中有 116 个本来可以完全摆下。把每次踢出上限从 2 增至 8，同一批图的完成数从 37 增至 107，可行图漏判占全部图的比例下降 **54.69 个百分点**（成对 bootstrap 95% 区间 46.09 至 63.28）。负载从 37.5% 升至 62.5% 时，完整图不可行从 3/128 升至 65/128，差 48.44 个百分点（39.84 至 57.03）。两个预设观察门槛均达到。在最高负载，预算 32 仍漏掉一个可行图。

预算 2、负载 62.5% 时，65 个最终不可行图中有 62 个提前停在了仍可行的前缀。该现象说明给停止时的键添加后续键，会改变对故障原因的解释。左图的分母固定为所有试验；高负载时可行图本来就更少。样本规模、单槽两表、均匀随机候选对和固定顺序限制了外推。

## 离线重跑与逐行核验

```sh
python3 -B research/v0.py
python3 -B -m unittest discover -s tests -v
python3 -B witness.py sweep --out /tmp/bucket-witness-reproduction
cmp evidence/trials.csv /tmp/bucket-witness-reproduction/trials.csv
cmp evidence/load-curves.csv /tmp/bucket-witness-reproduction/load-curves.csv
cmp evidence/study.json /tmp/bucket-witness-reproduction/study.json
```

一行原始数据对应一个图流、负载、预算。以下重放第 0 个图流在 48 个键、预算 2 时的输出。结果在键 31 失败，消费 43 次逻辑槽读取，失败前提交过 2 次踢出。

```sh
python3 -B witness.py generate --width 64 --keys 48 --graph-seed 13026401204237752499 |
  python3 -B witness.py inspect - --budget 2 --seed 1150156063440255929
```

`sweep --help` 可选自定义键数、宽度、预算、图流数和种子。复现预设比较请使用默认参数。研究数据和结论依赖的只有标准库。可选的制图程序 `python3 -B research/plot.py` 使用 Matplotlib 3.10.8，从已导出的 CSV 重新生成 SVG。

- [实验前写下的变量、门槛与证伪条件](research/protocol.md)
- [三种参考实现与论文的技术比较](research/references.md)
- [原始试验](evidence/trials.csv) · [条件汇总](evidence/load-curves.csv) · [配对统计](evidence/study.json)
- [有限图原型](research/v0.py) · [原型结果](evidence/v0.json) · [版本记录](versions/history.md)

## 证书与计数的含义

离线匹配按候选桶连通分量构造。树的每条边可占一个子节点，若有额外的边，把根设为这条边的端点并配给它。每个分量恰能安排 min(边数, 顶点数) 个键。对于缺额为正的分量，输出全部键及其候选槽位集合。验证器检查合法布局、缺额、集合不相交，以及上下界相等。在线广搜从两个候选槽寻找空位并倒序提交迁移；它独立验证完整可行性。测试另外穷举小图的全部左右选择。

probes 计入候选槽检查及每次向下一个槽的探查。committed_evictions 仅计成功插入的移动，失败时临时移动另记。算法首次失败即停，比较不同算法的总访问数须先对齐处理的前缀。CSV 中空的 first_failed_key 或 fail_prefix_feasible 表示已完成，0 表示实际数值。输出目录应独立于输入数据，sweep 会重写其中三个同名结果文件。
