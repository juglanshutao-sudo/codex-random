# P01–P04 独立评审 · 问题、文献与对照

评审人 `/root/research_sources`，2026-12-01。评审代码和输入固定为 `6d0e73acc4613ce514a791dcd5c1a03b7a997758`。四个目录共 48 个 Git 跟踪文件，逐一以 `git ls-tree -rz 6d0e73acc` 给出的 blob ID 同 `git hash-object --stdin` 校对后，复制到 `/tmp/atlas-lit-v1` 的四个独立目录运行。没有导入工作区的后续代码。下文列出的命令在各自副本中执行。科学结论分别受限于有限批、合成库存机制、离散测试网格和整数人口格点。

批次约定 `c8a7c20` 先于代码，给出四个项目的问题方向。P02–P04 的详细方案和首次结果在此分支同一次提交中出现，仓库历史能证明方向先于实验，不能单独为详细参数及判据的拟定时间作证。本评审检验这些条件下的研究结论。角色是独立任务实例，非跨模型、独立实验室或生产部署验证。

## P01 抽检停表

代码树 `2f80ea19f3772f2fb43289730405e6f7011a9df3`。阅读 README、V0 组合数基线、V1 状态递推、证书及两张结果表。NIST 的 (n,c) 固定接收规则与二项 OC 近似各有明确用处。序贯抽样的继续/接收/拒收三类行为只能作为概念比较。有限批的确定性截短及其 ASN 已有直接研究，Jassim 2009 的期刊摘要明确讨论在第 k 个次品或合格品出现时结束检查，并报告单次截短抽样的 ASN 推导。本评审查阅其摘要，未对其全文公式声称等价。项目可以将贡献具体限定为共同条件下四种策略的逐时刻联合质量、精确分数与逐路径核验证书。[NIST 固定方案](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc23.htm) · [NIST 二项近似条件](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc232.htm) · [Jassim 2009](https://jeasiq.uobaghdad.edu.iq/home/vol15/iss54/16/)

运行 `python3 verify.py > /tmp/atlas-lit-v1/cert01.json`、`cmp /tmp/atlas-lit-v1/cert01.json results/certificate.json`、`python3 baseline.py > /tmp/atlas-lit-v1/base01.csv` 和 `cmp /tmp/atlas-lit-v1/base01.csv results/v0.csv`。两个比对均返回 0。另用 Python 标准库组合数独立计算期望检查件数。对 t=0,…,n−1，计算 t 件样本中次品数 k 的超几何概率，将满足已启用边界都未命中的 k 相加，再对 t 求和。与原始 `quality.csv` 全部 164 行的均值逐分数相等。证书记录 4,616 份联合 PMF、75,768 个路径判定。D=6 时节省 28324/14763 件。

- **P01-L1，待补判据来源。** 批次约定明确提到“预设比例”，初审提交及其祖先未见具体数值和适用的 D。按每行平均节省/n 独立计算，41 种 D 中达到 10% 的有 37 种，达到 20% 的有 33 种，最小值为 D=3 的 22/285。阈值与量词改变答案。若存在事前留存的判据，请注明来源、时间、分母和适用批次。否则应明确原阈值无法核实，原扫描按描述性结果解释，新增检验写明制定时间。该问题不影响路径等价性。
- **P01-L2，待补直接对标。** 初审 README 的四项来源未直接比较既有的截短单次抽检。请为直接先例注明阅读层次和与本项目输出的异同，明确可复演工作量证书的贡献。现场工作量、返工成本和分类误差不在现有验证范围内。

## P02 缺货透镜

代码树 `5fe2eeeeb7e3680dcc0b9e5193c39c4c7a9f8d45`。阅读方案、风险集、样本生成、计分、原始种子表和汇总。Huh 等的原论文和电子附录 A 区分能辨识 D≤C 的场景与仅能辨识 D<C 的场景。对于整数销量，后者在 D=C 时无法观察到该点的需求事件，与实现先移除 cap=t 售罄行的次序吻合。该文设计自适应订货，附录还将订货量加一。此实验使用预定备货和单期持出损失，没有复现论文的自适应收敛定理。Ding 等针对流失销量能否观察的动态决策、Besbes 与 Muharremoglu 针对观察机制的遗憾比较，均在方案中正确限界。[Huh 等 2011](https://doi.org/10.1287/opre.1100.0906) · [电子附录 A，第 1 页](https://mitsloan.mit.edu/shared/ods/documents?DocumentID=2289) · [Ding 等 2002](https://pubsonline.informs.org/doi/10.1287/opre.50.3.517.7752) · [Besbes 与 Muharremoglu 2013](https://doi.org/10.1287/mnsc.1120.1654)

运行 `python3 -m unittest -q`，10 项通过。运行 `python3 stockout.py study --out /tmp/atlas-lit-v1/p02repeat`，对 `evidence/summary.csv` 和 `evidence/trials.csv` 分别以 `cmp` 比对，相同。配对主结果为校正减直接法 −2.859665/天，32 次有 31 次改善、1 次恶化。另独立构造精确的 1,000 行需求 × 库存混合分布，以原设定整数频数相乘生成观测。拟合在需求 1、3、5、8、13 上返回 CDF 0.10、0.30、0.58、0.84、1，销量分位数 5、校正分位数 8。对订单 0–14 穷尽计算期望损失，8 件最优，损失 287/50。以主实验 32 对订单直接对总体需求积分，精确平均差 −933/320，符号与持出评估一致。信息性上限使大样本均差变为 +0.892334，支持协议所限定的反例。

**P02-L0，科学陈述通过。** `unreached` 是有限样本曲线没有达到分位阈值。将其与已知观察机制导致的总体尾部不可识别分开，方案已对此作区分。代码快照尚无项目 README，可运行方案和证据见 `docs/protocol.md` 与 `evidence/`。

## P03 端点勘测

代码树 `1a28def603290352227cc8b790da53fda1c6619c`。阅读原论文中的无实极点 FH 混合式、Berrut 与 Trefethen 的重心插值背景、Bos 等对等距节点 Lebesgue 函数的定义及 SciPy 1.16.2 的 Runge 示例。实现权重与 SciPy 给出的式子仅差一个公共符号。连续区间的 Lebesgue 常数在文献中是函数在整个区间的上确界；程序的 `edge_lambda` 是边缘离散网格节点的最大值，原方案明确了该范围。17 至 33 节点的变化检验有限实验假设，不足以估测一般逼近阶。[Floater–Hormann 原文](https://www.inf.usi.ch/hormann/papers/Floater.2007.BRI.pdf) · [Berrut–Trefethen](https://doi.org/10.1137/S0036144502417715) · [Bos 等](https://www.inf.usi.ch/hormann/papers/Bos.2012.OTL.pdf) · [SciPy 示例](https://docs.scipy.org/doc/scipy-1.16.2/reference/generated/scipy.interpolate.FloaterHormannInterpolator.html)

运行 `python3 -m unittest -q`，5 项通过。`python3 compare_scipy.py` 对 SciPy 1.17.0、NumPy 2.3.5，以 15 个节点、1,000 个位置比较，十组最大差为 3.6593e−13。`python3 runge_scope.py --out /tmp/atlas-lit-v1/p03repeat` 生成 96 个条件，`diff -rq evidence/benchmark /tmp/atlas-lit-v1/p03repeat` 无差异。额外运行 `python3 runge_scope.py --nodes 17 33 --layouts uniform --functions runge cusp --grid 8193 --out /tmp/atlas-lit-v1/p03fine`。Runge 等距 FH3 边缘误差从 0.01005948 降至 0.00006250967，多项式从 14.39385 升至 5058.93909。原 1,001 点网格上的 |x| 反例在 17 和 33 个等距节点上，线性法整体误差均为零，FH3 对应误差 0.023745 和 0.011866。

**P03-L0，科学陈述通过。** 符号方向达到所选离散算子的扰动界；三个种子的响应不应被解释为随机噪声总体分布。初审快照尚无 README，方案已有测量范围，独立复验未见与其相抵触的数值方向。

## P04 席位悖论图谱

代码树 `d62afc38e9cce76bc5b82d88055790f1ee0581ba`。阅读方案、格点生成、Hamilton 平票枚举、除数路径、证书和汇总，并对照人口普查局方法示例、Young 文章及 Janson–Linusson 论文。前两者给出分配方式及现实席位限制的背景；论文研究给定人口份额、席位数趋于无穷时的概率，明确指出一般有理份额涉及额外问题。本研究的排序原始整数人口、有限席位步和仅留两端唯一解的条件构成不同的测量总体。[人口普查局](https://www.census.gov/about/history/historical-censuses-and-surveys/census-programs-surveys/decennial-census/methods.html) · [Young](https://www2.census.gov/about/history/historical-censuses-surveys/survey-census-history/decennial/fairness-in-apportionment-young.pdf) · [Janson–Linusson 原文](https://arxiv.org/pdf/1104.2137)

运行 `python3 verify.py` 及 `python3 oracle.py`，重现 1,035 个小规模实例与全部 82,920 个格点步，Census 与论文图 1 的算例通过。另用 `itertools.combinations_with_replacement` 生成满足总数 ≤32 的 3/4 组互质人口，按 `divmod(h*p[i],sum(p))` 独立分配最大余数，截断线并列则排除。低/中/高三带分别重得 32/4,135、204/11,195、1,281/44,224。另以每个向量的总人口 S 为一个完整周期重新计数，H=1,…,S，因余数在 H+S 复现且每组的整数配额增加其人口数，对应为 28/3,458、171/9,616、1,155/38,410。两种计权下方向一致。该额外试验检查有限窗敏感性，不将任一权重解释为选举发生率。

**P04-L0，科学陈述通过。** 高、低带之差限于两个端点都唯一的样本。若平票也纳入，原报告给出的逐步界在两带间相交，且共享端点可能使若干逐步极值无法同时达到，报告已注明。若要把界称为整条路径可达极值，须另交连续轨迹证书。

## 初审结论

P01 的停检等价及工作量数值通过。P01-L1 与 P01-L2 等待有版本的补充。P02–P04 所列的条件、对照和有限结论获得支持。若续作改变输入、扩展适用范围、引入新方法或将教育性基线称为独创新理论，需要针对新版本重验。
