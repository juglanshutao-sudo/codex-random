# Mass Round · 分到整件之后

八个项目各需要半件，总共只有四件。一次随机相位的系统舍入能让每项平均分到半件。若只关心其中四项，同样的配额可能让它们每次刚好拿到两件，也可能让它们要么拿走全部、要么一件也没有。这个实验把顺序、偏差和相关性的作用拆成可查的精确分数，并能给出使指定组方差最小的顺序。

## 从反例开始

在本目录使用 Python 3.10+ 标准库，已实测 CPython 3.12.14 / Linux。

```sh
python mass_round.py examples/alternating.json --group A --cells
python mass_round.py examples/blocked.json --group A
python order_certificate.py examples/alternating.json --group A
```

第一条的 `cells` 列出每个半开相位区间、完整分配和 A 组总件数。第二条保留原有项与组别，把 A 组的四项排到一起。两种排列中，每个条目的误差期望都是 0，每一对相邻条目的协方差都是 −1/4。A 组总数从两种等概率结果（0、4）变成一个结果（2），方差从 4 变成 0。[交错证书](evidence/alternating.json) · [成块证书](evidence/blocked.json) · [最优重排与原顺序比较](evidence/order-certificate.json)

换用自己的 JSON 行数组即可复算。每行含唯一文本 `id`、文本 `group` 与非负 `quota`，配额总和须为整数。可直接用整数、JSON 十进制数或分数字符串（如 `"7/12"`），小数也按其十进制表示精确读取。行顺序决定随机方案的联合分布，同时决定最大余数的平局顺序。默认输出所有行的摘要和所选组的总数概率；加 `--cells` 可导出完整相位证书。所有概率、偏差、协方差与损失用有理数字符串表示。若两组在真实流程中必须交错，证书的重排只能作为反事实比较。

![左图为交错与连续组的整数分布，右图为六项全部排序对应的组方差频数。](evidence/order-effects.png)

## 实验与比较

| 问题 | 条件及结果 |
|---|---|
| 如何保证总数 | 每个相位下，等距点恰好落入一行，行总和等于总预算。程序可枚举并交出每个相位区间的分配。 |
| 如何减少当次总平方误差 | 最大余数把单位优先给小数部分最大的行，平局按输入顺序。六项异质例的固定分配损失为 25/36，系统舍入的期望损失为 41/36。 |
| 如何得到单项无偏 | 均匀相位下，长度为 q 的区间期望包含 q 个点。相邻两项的协方差等于 max(0,a+b−1)−ab，其中 a、b 是各自配额的小数部分。 |
| 组内顺序有多重要 | 6 个不等配额的全部 720 种排序中，同一组三项的方差取 6 个值，从 11/144 到 131/144，顺序均匀时平均 239/720。360 种排序达到下界。 |

720 个排列使用配额 (1,2,3,5,6,7)/12，跟踪分子为 1、5、7 的行，组均值始终为 13/12。以上是该有限集合的穷举结果。更多项目、其他组划分或现实需求分布会产生不同数值。预声明的 H1、H2、H3 在设计范围内得到支持，解析推导和有限枚举分别见下列资料。[实验约定、推导与三个既有参照](docs/design.md) · [逐排列原始 CSV](evidence/permutations.csv) · [全分布及两端见证](evidence/permutations.json)

**可自由重排时的最优性。** 写组配额 t=k+f，k 取下整，0≤f<1。任一整数组计数 Y 若期望等于 t，则 (Y−k)(Y−k−1) 每次都非负。展开取期望即得 Var(Y) ≥ f(1−f)。把所选项连续排放，它们组成一个长度 t 的区间，Y 只能取 k 和 k+1，恰好达到下界。证书同时输出原分布、可实现的新顺序、概率和方差减少量。此结论针对单一指定组和允许自由排列的输入。

**计算方法。** 明细模式对累计配额的小数端点排序，在每个恒定相位单元内以精确上整之差计数。对 n 行、m 个单元，要输出 n×m 个整数。默认摘要通过圆弧长度算单项矩及相邻协方差，另按同时发生的边界转移合并组数分布，所需有理数运算量为 O(n log n)，与总件数无关。有理数整数位宽仍影响实际费用。独立组扫描在一次 16,384 行、16,384 个相位区间的测试中用了约 0.13 秒，得到 3 件及 4 件各半的精确组分布。计时针对只求组分布的调用；不含读写 JSON。[计时环境及原始运行](evidence/benchmark.json)

## 复现

```sh
python -B -m unittest -v
python -B reviews/p06_oracle.py
python -B experiment.py --csv /tmp/mass-round-orders.csv > /tmp/mass-round-summary.json
cmp /tmp/mass-round-orders.csv evidence/permutations.csv
cmp /tmp/mass-round-summary.json evidence/permutations.json
python -B benchmark.py
python mass_round.py examples/census.json --group all --cells
```

历史 20 席算例的最大余数分配为 4、6、2、8。独立格点计数、近整数配额、相同相位端点、非法输入与两种实现的交叉验证覆盖在测试中。本项目只使用原创 Python 实现和合成配额，Census 算例用公开人口数推导精确比例；三项参照的来源与所读范围见[设计约定](docs/design.md)。未建模多轮累计配额补偿、公平的价值判断、约束排序或多个重叠组的联合目标。

图由原始证据生成。可选重绘需要 Matplotlib 3.6+，命令为 `python evidence/plot_result.py`。核心实验只用标准库。

负责人 /root/p02，批次 20261201-cedar9ac7。独立审查分别检查[问题与已有工作](reviews/p01.md)、[方法实现](reviews/p03.md)、[复现与反例](reviews/p06.md)。[阶段记录](docs/stages.md)
