# 参照与工作流

查阅日期为 2026-12-03。本项目观察的是论文、作者发布的使用文档和说明页。实验数据另见 validation.txt，来自本地运行。

| 参照 | 实际查阅与对设计的影响 | 对照边界 |
| --- | --- | --- |
| [Karp 与 Miller，Parallel program schemata，1969](https://research.ibm.com/publications/parallel-program-schemata) | IBM 原始论文条目给出并发模型、确定性和有界性判定的研究目的。用作者问题中的有界性作每个库所的直接查询。 | 该条目的摘要没有列出实现接口；覆盖树规则核对下一篇的第 3.1 节。 |
| [Reynier 与 Servais，Minimal Coverability Set for Petri Nets，FI 2013](https://pageperso.lis-lab.fr/~pierre-alain.reynier/publis/fi13.pdf) | 第 3.1 节算法 1 和定理 3.1 描述分支内比较与 ω 加速，第 3.2 节区分跨分支剪枝。实现存储每次加速的祖先下标，另保留重复子节点以逐边核对。 | 论文的 MP 有额外的活动结点与完备性条件。本工具保存完整祖先树；在同一后继上逐次合法泵升至固定点是本实现的选择。 |
| [Geeraerts 等，CSC 0.1，作者页面更新于 2009-05-22](https://verif.ulb.be/ggeeraer/CSC.html) | 页面列出从覆盖集导出库所有界性，发布带实例的 .spec 源码包，展示 IST 符号结构的扩展性。按库所报告界、首次无界的树节点并随仓给实例。 | 该工具偏重紧凑的覆盖集，本版本保存可由第三方逐边检查的历史；未运行 CSC 计时。 |
| [Kaiser、Kroening 与 Wahl，Bfc 2.0.2，用法第 2–3 节](https://www.cprover.org/bfc/) | 作者演示从模型文件、参数化初态执行带目标的命令，查询两个线程是否能同时占用同一位置。这是批查同一标识各分量能否同时满足、演示互斥车间目标的直接工作流参照。 | Bfc 使用共享/局部线程状态及其转换语法，本工具使用普通 P/T 网的固定初标识和整型弧权。 |
