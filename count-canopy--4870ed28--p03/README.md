# 等努力计数林 · Count Canopy

A 柜收藏有 30 类，B 柜有 18 类。如果每柜只能随机检查 36 件，A 柜平均只能见到 8.78 类，B 柜却能见到 15.94 类。这个离线命令行工具接收两张有限计数表，计算给定检查件数下的预期类别数，并找出排名随件数翻转的位置。[查看收藏柜示例](examples/DEMO.md)

## 使用自己的数据

在本目录运行。核心工具和实验仅使用 Python 标准库，实测 CPython 3.12.14。每行给出组名、类别、该组该类的个体数。恰好两组，首见组为 A。支持缺席类别、显式零、中文名称和带引号的 CSV 文本。同一组中每个类别限一条记录。将比例换成有意义的原始个体数才可应用此模型。

```csv
group,category,count
东柜,木器,3
东柜,陶器,1
西柜,木器,2
西柜,陶器,2
```

```sh
python run.py demo
python run.py compare examples/tail2.csv --depth 8 36 144 240 > comparison.csv
python run.py scan examples/tail2.csv > intervals.csv
python run.py curve examples/two_crossings.csv --fraction
python run.py chance data/r08.csv --depth 36 --fraction
python -m unittest discover -s tests -v
python run.py experiment --output reproduced
diff -r evidence/registered reproduced
```

`--output` 指向新目录。抽样随机种子的逐格派生方式为 SHA-256(master/scenario/depth/group) 大端整数。A、B 独立，复现实验请采用相同 CPython 版本。深度单位为个体，最大值是两组总数中的较小值。CSV 的 `delta_a_b` 是 A 减 B。`same` 表示原始类别数与期望类别数同序，`reversed` 表示相反；`raw_tie`、`standardized_tie`、`both_tie` 分别表示原始、标准化、两套排序平手。`sign_a_b` 独立给出精确方向（−1、0、+1）。极小的非零差用科学记数法显示，其他近似显示到九位小数；`--fraction` 给出可验算的约分精确值。预注册证据的固定九位格式留存于 `evidence/registered`，读取其中接近零的量时用新命令 `curve` 查看。

## 原理

在含 N 个个体的给定表中，某类有 n 个个体。从中等概率无放回检查 m 个时，遗漏该类的概率为 C(N−n,m)/C(N,m)。把所有类出现的概率相加得到期望可见类别数。类别之间可以相关，期望的可加性仍成立。零抽时结果为零，全取时返回全部非空类别数。扫描比较每个合法整数深度，把连续同号区间合并；不假定两曲线只相交一次。运行成本随样本深度和整数位数上升。

## 登记实验得到什么

固定 A 有 600 个个体、30 类，其中 24 类各 r 个，剩余个体均分给六类。B 有 360 个个体、18 类，每类各 20 个。下表是每个预注册主条件的 A−B 期望差，单位为类。完整表的原始差均为 +12。

| r | 8 个 | 36 个 | 144 个 | 240 个 |
|---:|---:|---:|---:|---:|
|1|−1.81|−8.51|−6.24|−2.40|
|2|−1.59|−7.16|−1.85|+3.37|
|4|−1.18|−4.69|+4.02|+8.91|
|8|−0.48|−0.60|+9.37|+11.61|
|12|+0.05|+2.51|+11.14|+11.95|
|16|+0.39|+4.65|+11.72|+11.99|

H1 的四个尾部参数与 H2 的两种深度都跨过预先规定的 1 类差距。均匀对照在四种深度都同序。等总量反例中两柜各有 360 件，36 件的差仍为 −7.55 类。这表明不同总量既不足以保证这一构造族发生逆转，逆转也可以发生在相同总量下。[冻结预案](PREREG.md) · [原始输入](data/) · [四项判据](evidence/registered/checks.json)

24 个主条件、8 个对照和反例条件各做 400 对抽样，保留 12,800 对原始记录。r=8、m=36 时条件期望差为 −0.595，400 对中 A 较少 196 次、平手 70 次、A 较多 134 次。Monte Carlo 标准误估计的是模拟均值误差。即使 400 对都出现同样的差，经验标准误也可能为零，不能据此推断其他子集概率为零。[逐次记录](evidence/registered/draws.csv) · [逐格汇总](evidence/registered/summary.csv) · [所有整数深度](evidence/registered/curves.csv) · [有理数判定区间](evidence/registered/intervals.csv)

## 同一对表也会两次翻转

两柜各有 16 件，A 的计数为 (6,6,1,1,1,1)，B 为 (8,2,2,2,2)。抽 0 或 1 件平手，2–4 件时 A 的期望较高，5–10 件时 B 较高，11–16 件时 A 再次领先。第一次边界两侧的差为 +1/130 与 −1/52；第二次为 −1/4004 与 +1/12。实际逐一枚举两柜各自的 65,536 个有标号子集，全部 17 个深度的均值和单次大小关系概率都与算法相符。[输入](examples/two_crossings.csv) · [17 个深度穷举](evidence/extension/double-enumeration.csv)

![左图显示等总量样例在两个相邻深度间各改变一次期望差的正负号，右图比较预注册格中单次抽样三种结果的理论概率与观测频率。](evidence/extension/comparison.png)

`chance` 计算双方各自独立地随机抽一次时 A 类别数较少、相同、较多的概率。算法枚举每个类别选中 j 件的组合数，状态保存已选件数和类别数。接近全取时改为记录丢弃的个体及完全丢弃的类，再把两组边际分布合并。对 r=8、m=36，精确三态概率为 **52.06%、16.21%、31.73%**，原登记的 400 对观测频率为 49.00%、17.50%、33.50%。32 格都提供精确分数，属于独立审查后加入的分析。[全部精确概率与抽样次数](evidence/extension/rank-chances.csv)

## 数值精度与实测规模

A=(50,50)、B=(49,51)，各抽 51 件。只有 B 有可能全部抽到同一类，其概率为 1/C(100,51)。V1 把差显示为 0.000000000。现在单深度和整条曲线均显示严格正号及 1.010988608×10⁻²⁹，还可直接导出分数。[修正前](evidence/extension/v1_near_tie.csv) · [修正后](evidence/extension/v2_near_tie.csv)

单深度计算选用项数较小的等式，C(N−n,m)/C(N,m)=C(N−m,n)/C(N,n)。实测总数十亿、类别数为 (999999999,1)、抽五亿件时，期望恰为 3/2。这个例子只需处理一个单件类别。两组大小为 2,100 的三类表全深度扫描，逐深度直接组合数与整数递推都核对了 2,101 个差值，本机单次耗时分别为 0.432 秒和 0.045 秒。[原始计时](evidence/extension/scale.csv)

连续扫描需要遍历全部合法整数深度，大整数位宽也随样本量增长。精确三态分布的状态数量上界约为（较小的抽取或舍弃件数 + 1）×（非空类别数 + 1），每个类别还需遍历可选件数并进行大整数运算。在 600 与 360 件的 r=8 两表中，m=36 和 m=240 各次求三态概率耗时约 0.035 和 0.113 秒。没有实测十亿件稠密表的中心深度分布或全深度扫描。只需一个深度的均值时可直接使用 `compare`。

```sh
python -B run.py compare examples/near_tie.csv --depth 51 --fraction
python -B extension.py witness > witness.csv
python -B extension.py odds > odds.csv
diff evidence/extension/double-enumeration.csv witness.csv
diff evidence/extension/rank-chances.csv odds.csv
python -B extension.py scale
```

## 参照、适用范围与来源

- vegan 的 rarefy 给出个体稀释期望及曲线，本工具借鉴其整数计数语义，并提供两表精确符号的连续区间。vegan 还支持标准误估计。这里登记的标准误只度量模拟均值的精度。[vegan 文档](https://vegandevs.github.io/vegan/reference/rarefy.html)
- scikit-bio 的 subsample_counts 明确区分有放回和无放回，并提供种子。实验采用 Python 自带的按计数无放回抽样，保留完整抽样次序中的每次丰富度。scikit-bio 自身没有参与这里的运行。[scikit-bio 文档](https://scikit.bio/docs/latest/generated/skbio.stats.subsample_counts.html)
- Chao 与 Jost 讨论了按样本覆盖度进行丰富度比较。本研究回答检查相同件数时能见到多少类；每组调查覆盖度、漏测的新类别、总体丰富度和野外误差模型均超出这些有限合成表可支持的结论。向真实馆藏或生态调查推广还需要实际抽样设计与数据。[Chao 与 Jost，2012](https://pubmed.ncbi.nlm.nih.gov/23431585/)

计数表、模拟、源码和中文说明均为本项目生成。没有使用外部数据集或复制第三方实现，项目未另行指定软件许可证。负责人为 /root/p03，编号 20261202-4870ed28-P03。[迭代与验证记录](evidence/STAGES.md)

[本项目独立初审、修正与终验](../_lab/batches/20261202-4870ed28/reviews/P03.md) · [批次展览与完整性核验](../_lab/batches/20261202-4870ed28/report.md)
