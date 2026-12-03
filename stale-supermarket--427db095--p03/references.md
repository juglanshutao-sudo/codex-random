# 外部参照

实际查阅日期为 2026-12-02。三个参照均为论文，项目未打包论文、图或外部实现。

| 文献及查阅层次 | 可借用的能力 | 对本项目的约束与差距 |
|---|---|---|
| Mitzenmacher, *The Power of Two Choices in Randomized Load Balancing* (2001)。查阅期刊原文的模型定义、第 2.4 节和仿真段落。 [PDF](https://www.cs.colby.edu/courses/F17/cs231-labs/Mitzenmacher-2Choices-TPDS2001.pdf) | 定义 λn 泊松到达、单位均值指数服务和 FIFO，比较 1 个与 2 个即时选择。单选系统稳态平均逗留为 1/(1−λ)。 | 分开报告等待与逗留。理论模型允许有放回，作者仿真与本实验均取互异候选。本文有限 N 的批到达和旧信息需自行测量。 |
| Mitzenmacher, *How Useful is Old Information?* (2000)。在作者出版目录核实期刊版本，并实际阅读会议前身第 3 节周期性更新模型及第 4 节另一种延迟模型。 [期刊版](https://www.eecs.harvard.edu/~michaelm/postscripts/tpds2000.pdf) · [会议原文](https://www.eecs.harvard.edu/~michaelm/NEWWORK/postscripts/oldinfo-conf.pdf) | 在 kT 时发布公告板，区分当时公告值和实际值；对固定候选数的最短公告队列进行分析。 | 采用同步公告板，保留每次误判的两个实际队长。论文的连续延迟、异步或预测策略在本实验的范围之外。 |
| Vvedenskaya, Dobrushin & Karpelevich, *Queueing System with Selection of the Shortest of Two Queues: An Asymptotic Approach* (1996)。查阅 Math-Net 原刊英文摘要与书目信息。 [期刊摘要](https://www.mathnet.ru/eng/ppi298) | 英文摘要给出 λ<1、大 N、即时二选一条件下队长尾概率超指数下降。 | 把即时二选一与单选设为对照，并另报尾等待指标。原文的量为队长分布，本实验的等待 P95 和错选率没有对应的渐近等式；未核验俄文证明。 |
