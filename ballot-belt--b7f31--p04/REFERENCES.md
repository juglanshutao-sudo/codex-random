# 方法来源和对照

以下页面均于 2026-12-01 实际打开阅读。下列比较依据官方文档。本项目没有运行 R 软件包。

| 参照及直接观察 | 本项目追赶的能力 | 与参照的差距 |
| --- | --- | --- |
| NIST/SEMATECH，e-Handbook §6.2.3.2。工作流先给出 (52,3) 计划，按缺陷率列出二项式验收概率，再用 AQL/LTPD 两点设计；明列批量远大于样本量的近似条件。 | 复核表内点，量化有限批量等概率无放回抽样下的偏差。 | 研究限于单次抽检，未分析返工后的平均出厂质量和检验成本。[原文](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc232.htm) |
| R stats，The Hypergeometric Distribution，Details / Source。phyper 的 lower.tail 为包含端点的 P(X≤x)，文档给出可行支撑与无放回方差，并描述基于密度计算 CDF。 | 将 m=D、n=N−D、k=样本数，复核支撑、尾部方向及组合值，用整数进行临界等号比较。 | 研究采用精确有理数，面向小批次；没有 R 的广泛向量化和大型参数数值算法。[原文](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/Hypergeometric.html) |
| Andreas Kiermeier，AcceptanceSampling 1.0-10，find.plan。文档规定 PRP 的最低验收率与 CRP 的最高验收率，支持超几何模型输入批量 N，寻找最小样本。 | 明确区分消费者风险与生产者风险，比较两种采样模型在同一风险约束下的实际表现。 | 初始实验只给消费者单侧约束；成熟软件还覆盖泊松、正态和测量值抽样。[原文](https://search.r-project.org/CRAN/refmans/AcceptanceSampling/html/find.plan.html) |

研究价值源自一个具体决策：把手册中很大批量的近似方法移到几十件的小批次时，整数门槛可能改变。频率、规模与损失未通过访谈估计。

V3 已实现单次整数缺陷数的双风险最小抽样设计，两种校准分别搜索到物理批量上限 N，并用同一超几何分布评估实际两端风险。核验依据是 N≤9 的所有门槛穷举及保存的演示输出。未运行 R 软件包，未将数值宣称为逐例对 R 的交叉验证。
