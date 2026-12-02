# Queue Glass · 队列剖面镜

面向研究非抢占单服务器调度的工程师，检验按运行时长预估调度对有限到达序列的平均流转时间、95 分位和长作业超时比例的影响。对照 FCFS 和已知真实时长的就绪队列 SJF。所有策略在相同到达、服务、随机扰动下完全排空。检验条件包括负载、成批到达以及预测与真实时长同向、独立、反向的关联。对每个种子输出配对指标和不确定性区间，构造能手算的反例。条件结果依赖合成数据，不构成生产性能结论。

备选方向：无参考打字节奏校准器。输入单键固定次数的计时观测，比较中位数与截尾估计对预先标记的误触/漏击的漂移容忍度，输出偏差和失败条件。不同于任务队列模拟。

- Michael Mitzenmacher, Scheduling with Predictions and the Price of Misprediction, ITCS 2020. 论文提出用真实和预测服务时间的联合分布衡量预测误差的代价。我们对同一工作负载配对调度。论文的队列解析表达式不直接用于本项有限流。https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITCS.2020.14
- Matteo Dell'Amico et al., Revisiting Size-Based Scheduling with Estimated Job Sizes, MASCOTS 2014. 测试服务时长偏斜、估计误差以及大作业低估的影响，并分真实时长考察 slowdown。此处研究非抢占调度，通过强制反向排序构造失败样本。本项不含其真实轨迹重放或抢占机制。https://arxiv.org/abs/1403.5996
- Nikhil Bansal & Mor Harchol-Balter, Analysis of SRPT Scheduling: Investigating Unfairness, SIGMETRICS 2001. 论文比较抢占策略及处理器共享，按作业大小刻画 slowdown。沿用 slowdown 定义，另统计长作业的有限时间超阈比例。模型允许有限排空，不能据此判定无限流中的饥饿。https://www.cs.cmu.edu/~harchol/Papers/Sigmetrics01.pdf
