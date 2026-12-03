# 参照及需求出处

2026-12-02 通过网页阅读器打开以下原始资料。程序和数值实验为本项目独立编写。

| 资料与核对位置 | 直接观察 | 本项目采用与差距 |
|---|---|---|
| [Steven Lalley, Branching Processes](https://galton.uchicago.edu/~lalley/Courses/312/Branching.pdf)，§1 定义、式 (1)(3)、§1.2 | 独立同分布的后代数产生卷积转移核，单祖期望为 μⁿ，亚临界状态最终消失 | 实现精确卷积并在逐代比较中展示期望和消失概率。讲义还发展分枝过程的极限定理，程序只计算有限支撑的单型过程。 |
| [Aditya Singh, The Galton–Watson Branching Process](https://math.uchicago.edu/~may/REU2024/REUPapers/Singh.pdf)，§2.3 及 §4.1 | §2.3 分析最小不动点；§4.1 使用各半零子/二子计算总后代数的生成函数 | 把同一个后代律作为临界对照，另用超临界二点律验 2/3 根。本项目输出每代现存人数，累计总后代与多型扩展留在文献。 |
| [Kyle Siegrist, Discrete-Time Branching Chains](https://www.randomservices.org/random/markov/Branching.html)，Basic Theory / Extinction and Explosion | 多初祖过程等价于若干单祖独立过程求和，条件转移是卷积幂 | 对数目为 n 的初祖采用 qⁿ，并用条件卷积单独核实。本文图示和模拟工具涵盖多种分布，项目选择输入有界概率表和导出精确短期分布。 |

工单按批次登记和索引对比，将越垒链首达（20261201-fadabdc2-P01）及空间分枝（20261201-a93e6c-P10）列为近邻。这是分配时给出的历史比对，本项目未重新审阅近邻实现。对前者，本项目用独立家谱人数的吸收代替位置越垒；对后者，项目观察整条家谱的灭绝时间及截止期，而非空间布局。由文献的“相同均值可决定期望”及“灭绝由整个生成函数决定”，推断读者会受益于并排输入和有限跟踪缺口的量化；这属于教学判断，未经用户调研验证。
