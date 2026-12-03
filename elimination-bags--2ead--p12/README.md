# 消元序与树分解检验台

只改变消元顺序，同一张图能得到多大的袋？在终端输入 PACE 图和一个顶点排列，即可逐步检查填边、袋、本步宽度和峰值，并将自己的顺序与最少填边法、精确最优顺序并排研究。需要 Python 3.10+，仅使用标准库。

## 从七桥图开始

```bash
python3 bags.py solve examples/bridges.gr --order "1 2 3 4" --td bridges.td
python3 bags.py check examples/bridges.gr bridges.td
```

这张图把柯尼斯堡的四块陆地编号，按历史七座桥记录七条边，其中两对为平行边。先消去顶点 1 时，邻居 2、3、4 中唯有 2 与 3 尚未相邻。补上这条边后首袋为 {1,2,3,4}，整条顺序宽度为 3。如果先消去顶点 2，可得到宽度 2。默认写出的 bridges.td 对应精确顺序。实例为项目自行转录。[七桥问题的历史图](https://mathworld.wolfram.com/KoenigsbergBridgeProblem.html)

## 换图、换顺序、验证

```bash
# 对一条路径尝试先消去中点，把这个顺序的证书写出
python3 bags.py solve examples/pace-path.gr --method given --order "3,2,4,1,5" --td my-path.td

# 从标准输入读取自己的图，打印机器可读回放
python3 bags.py solve - --format json <<'GRAPH'
p tw 3 2
1 2
2 3
GRAPH

# 将启发式分解直接传给独立检查器
python3 bags.py solve examples/bridges.gr --method min-fill --format td | python3 bags.py check examples/bridges.gr -

# 检查比赛发布的含空袋的证书
python3 bags.py check examples/pace-path.gr examples/pace-path.td
```

图首行写 `p tw n m`，接下来每行写两个从 1 起的顶点编号。m 计入平行边和自环，`c` 开头的行可写注释。自环通过顶点覆盖条件处理，平行边共用一个袋即可。空图采用单个空袋，宽度 −1。不同分量的根袋依次连接，孤点保留单点袋。

`--method exact` 比较精确树宽和最少填边上界，若指定 `--order` 也会回放该次序。`--method given` 和 `--method min-fill` 可以跳过指数级求解。平手时最少填边法选编号最小的顶点。每个结果都基于完整排列。状态 0 表示成功，输入、证书和文件错误退出 2，诊断写入标准错误。无效输出路径不会留下写到一半的证书。

## 找出贪心从哪一步开始吃亏

```bash
python3 bags.py explain examples/min-fill-gap.gr
python3 bags.py explain examples/min-fill-gap.gr --order "8"
python3 bags.py explain examples/min-fill-gap.gr --order "8 2" --format json
```

八点反例的最少填边序列从 8、1 开始，宽度为 5，全图最优为 4。先消 8 时仍能达到 4；第二步的七个候选都要补三条边。选 1 会立即遇到五个邻点，选 2 当下只有三个邻点，却会留下精确树宽为 5 的残余图。选 3、4 或 6 均可保住 4。程序给出每种选择的一条最佳续序，可以复制到 `solve --order` 重放。

`explain` 接受空前缀（`--order ""`）、部分前缀或完整顺序。省略前缀时追踪最少填边法。每一行给出已经承担的峰值、残余图的精确树宽以及二者的最大值，即固定该前缀后的最小整序宽度。第一次超过原图最优的行展开所有备选。部分前缀结束处还可查询下一步全部备选。当前缀已造成损失，最佳续序以该前缀为条件。

## 如何判断答案

- 一次消元先把尚存邻点两两接通，再删去所选顶点。每步的袋包含所选点与当时所有邻居，峰值为到此为止的最大邻居数。
- 对已消去集合 S 和下一顶点 v，原图中从 v 出发、内部点全属 S 的路径终点，就是当前未消邻居。对每个候选 v 计算新峰值，在 S∪{v} 保留最小值和前驱，即可回溯最优序。一共 2 的 n 次方个状态，最坏有 n·2 的 n−1 次方个转移，每次转移至多遍历 n 个顶点的邻接位集。
- 每个袋连接到将最早消去它剩余邻点的袋。邻点填成团，保证子袋去掉所消顶点后的部分包含于父袋。检查器单独读取文本，测试袋树、顶点覆盖、边覆盖、运行交集，以及实际最大袋大小。检查结果提供该证书的宽度，精确性由动态规划和穷举对照支持。
- 教学版本精确求解按连通分量拆开，每个分量限 16 个顶点，即 65,536 个状态。x86_64 / Python 3.12.14 上五组 16 点图的单次实测为 0.106–0.195 秒。该范围只描述这些输入。求解和回放的输入总量限 100 点，超过 16 点的连通分量仍可选择最少填边法，独立检查器不受求解顶点上限约束。

## 复现

```bash
python3 evidence/v0/probe.py
python3 -m unittest discover -s tests -v
python3 evidence/v1/bench.py
python3 evidence/v3/oracle.py
sha256sum -c evidence/v3/SHA256SUMS
```

外部验算可在已安装的工具目录运行 `td-validate examples/bridges.gr evidence/v1/bridges.td`。本次使用的上游源码 blob 为 `9d151934a5dad91d564ecb7ee8d69c94ee2cb3d9`，g++ 14.2.0 以 C++11 和 -O2 编译。结果保存在 evidence/v1/external.txt。[PACE 独立校验器](https://github.com/holgerdell/td-validate)

## 参照与差距

| 参照 | 实际对照 | 当前边界 |
|---|---|---|
| [PACE 2017 格式及挑战](https://pacechallenge.org/2017/treewidth/) | 解析附录 A 的路径和附录 B 的四袋证书，自行求得宽度 1，并读出公布证书的宽度 2 | 该工具面向桌面小图，未在完整挑战集上争取排名 |
| [NetworkX 最少填边法](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.approximation.treewidth.treewidth_min_fill_in.html) | 逐点统计补团所需缺边数，报告启发式上界和每次选择的结果 | 编号破同分，具体次序可能与不同实现不同；八点反例上同分的七个候选导致两种不同可达宽度，当前实现允许比较全部续序 |
| [td-validate](https://github.com/holgerdell/td-validate) | 用独立上游 C++ 可执行文件校验七桥图导出结果；本地 Python 检查器还能指明出错的顶点、边或袋宽 | 上游只检验证书有效性；已对七桥、50 点断开图及八点反例的两种输出实际运行上游程序 |

50 点断开样本可用 `python3 bags.py solve examples/separate-cycles.gr --format json` 运行，精确分量宽度为 2、2、2、2、0、0。完整分解由 50 个袋组成。

V0 至 V3 的过程和原始证据在 evidence/ 下各阶段目录。V1 和 V2 的源码快照分别位于对应阶段的 frozen-source.tar.gz。在单独目录解开历史快照即可运行相应阶段代码。

## 发布与独立复验

[独立审查与修正记录](reviews/independent.md) · [可直接查看的成果](evidence/v3/after-8.txt) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P12.json)

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
