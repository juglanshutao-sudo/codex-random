# Changeover · 有向换型时间如何改变最优预约

一台设备收到一批时段固定、价值不同的预约。上一次做哪种颜色决定下一次换型需要多久。这个可复现实验让运筹研究者比较四种选单方法，追踪一次错误选择怎样影响整条预约链。代码和全部结果均可离线运行。

在 24 个密集实例上，先忽略换型求解、再从已选预约中做最优删减，其收益损失中位数随换型倍率 0、1、3 分别为 **0%、9.65%、18.60%**。在稀疏实例中，相同数字是 **0%、5.63%、10.01%**。构造样例可以反转不同启发式的优劣，故这些结果只描述这里研究的分布。

## 从三条预约开始

在本目录运行，需要 Python 3.10 以上和标准库。验证环境为 CPython 3.12.14。

```sh
python3 changeover.py solve examples/bridge.json --trace
```

输入的三条相邻预约 A、B、C 价值分别为 6、1、6。A 到 C 需要 4 个时间单位，A 到 B 和 B 到 C 均为 0。最优结果为 A→B→C，收益 13。优先安排价值大的预约时，先接受 A，再尝试 C，发现 A→C 的剩余时间为 −3，于是拒绝 C；随后接受 B，最终收益为 7。这个例子也说明从可行链中删除一条预约可能使新相邻的两项失去可行性。

```sh
python3 changeover.py case premium --slots 8 --base 8 > /tmp/changeover-case.json
python3 changeover.py solve /tmp/changeover-case.json --trace
python3 changeover.py case random --seed 11 --density dense --scale 3 > /tmp/changeover-seed11.json
python3 changeover.py solve /tmp/changeover-seed11.json
python3 -m unittest -v
run_dir=$(mktemp -d)
python3 changeover.py study "$run_dir"
diff -r evidence/results "$run_dir"
```

`case` 可生成 premium、singleton、bridge、random 四类输入。也可按 [bridge.json](examples/bridge.json) 写入自己的整数预约。颜色从 0 编号，时段为左闭右开。矩阵的行代表前一项颜色，列代表下一项颜色。时间可为负数，长度与价值必须为正数；ID 唯一。首项可直接开始。离线计算中所有信息同时可见，只有实际完成的相邻预约会改变设备颜色。

## 方法与验算

- **exact** 按结束时间排序。对当前预约 j 与每种已出现颜色 c，二分查找结束时间不超过「j 的开始时间减去 c 到 j 的换型时长」的前缀，读出该前缀中以 c 收尾的最佳收益。累加 j 的价值并保存前驱。任一可行链的倒数第二项都属于某个被查询前缀；相反，所得前缀最优链都能接上 j。沿结束顺序归纳可得最优值。复杂度为 O(n log n + n C log(n+1))，C 为出现的颜色数。矩阵占用额外的 O(C_input²) 空间，普通求解用 O(n+C) 辅助空间。开启完整决策跟踪会增加 O(nC) 输出。
- **repair** 先按普通加权区间调度得到忽略换型的最优链，再在这条链选中的预约中运行有向换型精确求解。它给出该候选集合可达到的最大收益。原始无换型目标仅作为上界。相等收益时，普通算法跳过当前尾项。精确算法优先选排序较早的尾项。
- **density / weight** 分别按价值与时长之比、按价值降序尝试插入。价值密度使用有理数直接比较。每次插入同时检查左右邻居，拒绝时记录第一条不可行边。相同优先级依次比较价值、结束时间、开始时间与 ID。
- **独立校验** 在 64 个 12 项实例上枚举全部 262,144 个子集。对实验中每一个 64 项实例及规模对照，另外用按开始时间排序的二次扫描验证。测试还检查镜像时间与矩阵转置、输入逆序、临界点、非对称和非传递换型。数据、种子和预先约定见[设计稿](evidence/design.md)。

## 结果与可检查的证据

配对网格含 48 份预约集合，每份分别在 3 个换型倍率下重复求解，合计 144 次。每格使用种子 0 到 23，64 条预约，3 种颜色。密集与稀疏两组共用种子，不作独立抽样显著性推断。下表是相对最优收益损失的中位数，单位为百分比。

|时段组|换型倍率|精确删减|密度优先|价值优先|
|---|---:|---:|---:|---:|
|密集|0|0.00|5.28|11.04|
|密集|1|9.65|12.95|14.88|
|密集|3|18.60|13.37|17.69|
|稀疏|0|0.00|6.32|5.23|
|稀疏|1|5.63|8.04|5.50|
|稀疏|3|10.01|12.95|11.20|

在 8 个连续时隙的交替溢价实例中，每个时隙的两种颜色价值为 8 和 9，较高价颜色交替变化。跨色需 9 个单位。无换型链收益 72，删减后只剩 36；保留一种颜色的全部时隙可取得 68。另一组中，单个价值 9 的红预约会挡住全部蓝预约。8 个价值 8 的蓝预约合计 64，删减保住 56，价值和密度优先各只得到 9。两类样例均在 4、8、16 和 32 个时隙验证。可查看[构造族原始结果](evidence/results/families.csv)、[完整决策跟踪](evidence/results/premium.json)及[单个高价预约的见证](evidence/results/singleton.json)。

每个随机实例的收益见[逐例记录](evidence/results/paired.csv)。各方法的命中次数、中位数、最大损失和对应种子见[汇总](evidence/results/summary.csv)。[逐例预约链](evidence/results/paths.jsonl)保存选择的 ID、相邻边余量和首次路径分歧。出现并列最优时，路径分歧本身不代表收益损失。

在 2,048 条预约、8 种颜色的规模检查中，颜色索引发出 16,384 次前缀查询，二次算法检查 2,096,128 个预约对，两者收益均为 9,388。前缀查询包含二分查找，预约对检查只需常数次运算。这组数据比较访问结构。没有测量耗时倍数。[规模数据](evidence/results/work.csv)

## 阅读来源与边界

- Kolen、Lenstra、Papadimitriou、Spieksma（2007）给出固定起止作业的定义和按接受价值计分的目标。这里额外规定单机与有向矩阵，未覆盖其多机模型。[Interval Scheduling: A Survey](https://feb.kuleuven.be/public/u0037710/papers/nrl2007kolenpaper.pdf)
- Kevin Wayne 的 Kleinberg–Tardos 教学材料（2021 年修订，第 7–16 页）给出普通加权区间的二择一递推和贪心反例。本项目使用该递推构造上界，加入候选集合内再优化，并记录每种末颜色的前驱。[Dynamic Programming I](https://www.cs.princeton.edu/~wayne/kleinberg-tardos/pdf/06DynamicProgrammingI-2x2.pdf)
- 2025 年的橡胶压延调度研究以相邻作业的颜色和温度变化建模，使用图上的路径编码可行顺序。这里固定预约的真实时段，研究选择与拒绝，未采集其生产数据或检验工业收益。[Computing an optimal single machine schedule with sequence dependent setup times using shortest path computations](https://arxiv.org/abs/2507.20611)

以上来源于 2026-12-01 查阅。文献仅作方法参考，未分发其正文、图片、数据或代码。所有输入数据均由本项目的合成器产生。运行、测试与产物生成仅用 Python 标准库。结果适用于确定性单机预约，无共享换型人员、可移动预约窗口或不确定工时。算法证明支持这里的模型，基线的表现取决于给定分布和并列选择。[阶段与验证记录](evidence/stages.md)

## 同收益提案改变修复结果

普通 WIS 可能给出多个忽略换型时长、但同样最优的作业序列。一位独立评审调换平局偏好后，144 个注册实例中有 22 个得到不同的修复收益。现在可用 `python3 changeover.py solve examples/bridge.json --tie-limit 100` 计算最优提案的准确总数，并检查至多 100 个。输出给出已经检查的个数、是否穷尽、观测到的最好和最坏修复，以及对应的作业序列。未穷尽时保留下限与上限见证的观察性质。

在注册的 144 例上重跑全部最优提案，其中 **11 例**通过尝试其他平局序列严格改善了默认方案。换型强度为 3 时，稠密组的中位损失由 18.60% 降到 15.82%，稀疏组由 10.01% 降到 9.66%。尝试平局序列仍可能错过带换型约束的真正最优作业。执行 `python3 -B tie_study.py --out /tmp/changeover-ties` 重现。[逐例对照](evidence/ties/tie_values.csv) · [11 个改善见证](evidence/ties/improved_witnesses.json)

[独立终审](../_lab/batches/20261201-003cd6c1/reviews/P04-final.md) · [批次作品与复验](../_lab/batches/20261201-003cd6c1/README.md)
