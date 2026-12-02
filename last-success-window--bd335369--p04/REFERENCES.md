# 文献与相邻项目

查阅日期 2026-12-02。这里只实现已知方法并给出可以自行核算的例子。

| 材料 | 核读位置和对照 |
| --- | --- |
| F. T. Bruss (2000), *Sum the odds to one and stop* | Annals of Probability 28(3), 1384–1391，第 1 节与定理 1。已知独立指标下，从末期往前加赔率可求停止后缀。本实验保留这套选窗规则，再按相关链的分布对它计分。[论文](https://doi.org/10.1214/aop/1019160340) |
| S.-R. Hsiau 与 J.-R. Yang (2002), *Selecting the last success in Markov-dependent trials* | Journal of Applied Probability 39(2), 271–281。出版页摘要明确研究齐次及非齐次 Markov 试验的最优停时，齐次情形已有完整分析。本实验限定平稳二态齐次链，贡献为两种基准的精确复算、逐期判据与路径证书。此处查阅范围为摘要和出版信息。[出版页](https://doi.org/10.1239/jap/1025131425) |
| T. S. Ferguson, *The Sum-the-Odds Theorem with Application to a Stopping Game of Sakaguchi* | 第 1 节式 (1) 给出独立规则的一种平局约定。第 2–3 节用条件概率描述继续至下次成功的价值，讨论一步前瞻成立的单调性条件。我们的继续价值包含此后每期重新决策的可能，直接作有限期反推。[作者 PDF](https://www.math.ucla.edu/~tom/papers/oddsThm.pdf) |

本库中时间最接近的登记 P03「押在末次命中」从独立伯努利训练历史估计各期成功率，再比较估计阈值、神谕和只选末期。本实验把 p 与转移概率视为已知，固定每期边际，改变相关性，允许最优可停集合带空档，再把它与每一个后缀比较。两者共享末次成功目标。[P03 登记](https://github.com/juglanshutao-sudo/codex-random/blob/84b8f01a70ef8dcc94e3d4f5362eac2be8eccaf9/registry/20261202-09cc1fc359/P03.json)

目录中的 stopping-ledger--fd6--p02 研究顺序抽查置信区间，relay-pool-trials--6f39c2--p01 用相关链比较组检成本。本实验的反馈是一次选中最后一个 1 的概率。
