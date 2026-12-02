# Bucket Witness · 桶位见证

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

两选一哈希表报告插入失败时，研究者可以保留键的候选桶与到达顺序，在这里检验失败当时的前缀是否还有合法摆法。工具同时给出整个输入的最大可放置数、具体布局和不足的槽位。运行需要 Python 3.10+ 标准库，复现环境为 CPython 3.12.14。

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

![固定 128 个图流，以所有图及可行图为分母的漏判率与预算 2 的早停分类](evidence/load-curves.svg)

负载 50% 时，128 个图中有 116 个本来可以完全摆下。把每次踢出上限从 2 增至 8，同一批图的完成数从 37 增至 107，可行图漏判占全部图的比例下降 **54.69 个百分点**（成对 bootstrap 95% 区间 46.09 至 63.28）。负载从 37.5% 升至 62.5% 时，完整图不可行从 3/128 升至 65/128，差 48.44 个百分点（39.84 至 57.03）。两个预设观察门槛均达到。在最高负载，预算 32 仍漏掉一个可行图。

预算 2、负载 62.5% 时，65 个最终不可行图中有 62 个提前停在了仍可行的前缀。该现象说明给停止时的键添加后续键，会改变对故障原因的解释。左图以全部 128 个图为分母，中图只计可行图。预算 2 时，负载 50% 的条件漏判率为 79/116（68.10%），负载 62.5% 为 62/63（98.41%）。同一批数据以全部图为分母则从 79/128（61.72%）降至 62/128（48.44%）。预算 8 的条件漏判率相应为 9/116（7.76%）和 25/63（39.68%）。样本规模、单槽两表、均匀随机候选对和固定顺序限制了外推。

## 同一迁移上限，换一条搜索路径

V3 跟进了 libcuckoo 在两个桶端同时寻找短路径的做法。对两个策略都规定每个新键最多搬移 2 或 8 个旧键，允许广搜查看两个起点与它们的后继。每个条件复用原来的 128 个图流。下表是完成全部键的图数，最后一列为共同处理至较早停止处后，每对图的广搜减踢出逻辑探查数中位数。

| 键数 / 负载 | 迁移上限 | 有放置解 | 踢出完成 | 广搜完成 | 仅广搜 / 仅踢出完成 | 探查差中位数 |
|---|---:|---:|---:|---:|---:|---:|
| 64 / 50% | 2 | 116 | 37 | 79 | 44 / 2 | 0 |
| 64 / 50% | 8 | 116 | 107 | 116 | 9 / 0 | −1 |
| 80 / 62.5% | 2 | 63 | 1 | 14 | 14 / 1 | +1 |
| 80 / 62.5% | 8 | 63 | 38 | 57 | 23 / 4 | −3 |

主条件的完成率差为 32.81 个百分点（95% 成对区间 24.22 至 41.41），达到 5 个百分点的追加预测门槛。逐次选择当前的最短搬移路径会改变以后遇到的槽位；在主条件就有 2 个图仅踢出法完成。上述比较对齐了迁移上限，未限制广搜所读槽位。每个图仍可从原始行的两个种子重放，用 inspect 的 bounded_augment 查看同等预算下的广搜布局。这个模型未模拟真实并发哈希表的锁、缓存或扩容。

只改变 mixed 示例五个候选对的到达顺序、保留相同位置的起始侧，30 种不同顺序的最大放置数始终为 4。其中 26 种在编号 4 处遇到结构不足，3 种在编号 3 处提前耗尽预算，1 种在编号 2 处提前耗尽预算。[追加试验约定](research/followup-protocol.md) · [512 行配对结果](evidence/followup/bounded-pairs.csv) · [30 种顺序](evidence/followup/orders.csv) · [汇总](evidence/followup/comparison.json)

## 离线重跑与逐行核验

```sh
python3 -B research/v0.py
python3 -B -m unittest discover -s tests -v
python3 -B witness.py sweep --out /tmp/bucket-witness-reproduction
cmp evidence/trials.csv /tmp/bucket-witness-reproduction/trials.csv
cmp evidence/load-curves.csv /tmp/bucket-witness-reproduction/load-curves.csv
cmp evidence/study.json /tmp/bucket-witness-reproduction/study.json
python3 -B witness.py compare --out /tmp/bucket-witness-comparison
diff -r evidence/followup /tmp/bucket-witness-comparison
```

一行原始数据对应一个图流、负载、预算。以下重放第 0 个图流在 48 个键、预算 2 时的输出。结果在键 31 失败，消费 43 次逻辑槽读取，失败前提交过 2 次踢出。

```sh
python3 -B witness.py generate --width 64 --keys 48 --graph-seed 13026401204237752499 |
  python3 -B witness.py inspect - --budget 2 --seed 1150156063440255929
```

`sweep --help` 可选自定义键数、宽度、预算、图流数和种子。复现预设比较请使用默认参数。study.json 标注运行配置。单个图流可以重放点估计，区间字段为 null；某条件下没有可行图时，CSV 中条件漏判率留空。研究数据和结论依赖的只有标准库。可选的制图程序 `python3 -B research/plot.py` 使用 Matplotlib 3.10.8，从已导出的 CSV 重新生成 SVG。

- [实验前写下的变量、门槛与证伪条件](research/protocol.md)
- [三种参考实现与论文的技术比较](research/references.md)
- [原始试验](evidence/trials.csv) · [条件汇总](evidence/load-curves.csv) · [配对统计](evidence/study.json)
- [有限图原型](research/v0.py) · [原型结果](evidence/v0.json) · [版本记录](versions/history.md)

## 证书与计数的含义

离线匹配按候选桶连通分量构造。树的每条边可占一个子节点，若有额外的边，把根设为这条边的端点并配给它。每个分量恰能安排 min(边数, 顶点数) 个键。对于缺额为正的分量，输出全部键及其候选槽位集合。验证器检查合法布局、缺额、集合不相交，以及上下界相等。在线广搜从两个候选槽寻找空位并倒序提交迁移；它独立验证完整可行性。测试另外穷举小图的全部左右选择。

probes 计入候选槽检查及每次向下一个槽的探查。committed_evictions 仅计成功插入的移动，失败时临时移动另记。算法首次失败即停，比较不同算法的总访问数须先对齐处理的前缀。CSV 中空的 first_failed_key 或 fail_prefix_feasible 表示已完成，0 表示实际数值。输出目录应独立于输入数据，sweep 会重写其中三个同名结果文件。
