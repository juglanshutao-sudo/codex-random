# 能力对照

2026-12-01 直接查阅下列原始论文正文。仓库仅收录原创程序、计算数据和文字，未搬运论文图版。

| 参照与实际查阅位置 | 采用的方法和验收点 | 本项目的针对性与边界 |
|---|---|---|
| Dyson 与 Falk，1992，*Period of a Discrete Cat Mapping*，式 (1.1)、(1.8)、第 2 节 N=161 与 N=29 的计算 | 用完全相同的矩阵；独立算得的两项周期应为 24 和 7。周期表示整个网格同时恢复 | 本实验联结全局阶、局部初态和观测窗口。论文的数论上界证明保持为外部参照。[原文 PDF](https://www.aquila.infn.it/ciuchi/didattica/MS/Notes/02_Foundations/references/Dyson-PeriodOfADiscreteCatMapping.pdf) |
| Baake、Roberts 与 Weiss，2008，*Periodic orbits of linear endomorphisms on the 2-torus and its lattices*，§2.2，式 (4)–(7) | 用模 n 的整数对替代有理格点，用 gcd(det A,n)=1 检查可逆性，全局阶等于非空周期长度的最小公倍数 | 输出分解和可检查的回归数据，范围限于二维有限置换；原文还涉及连续环面与 ζ 函数。[原文 PDF](https://arxiv.org/pdf/0808.3489) |
| Baranger、Latora 与 Rapisarda，2000 预印本，*Time evolution of thermodynamic entropy for conservative and dissipative chaotic maps*，§II 式 (1)–(2) 与图 2 | 由每格所占概率算 Shannon 熵。原文计算在每轴 400 格、随机布置 10⁶ 点和 100 个初始历史上寻找中段斜率 | 我们追踪同一有限格上的确定性点集至完全回归，以 bit 报告早期峰值，且附配对对照。原文的斜率和连续动力学解释不作为本实验的测量结果。[原文 PDF](https://arxiv.org/pdf/cond-mat/0007302) |
