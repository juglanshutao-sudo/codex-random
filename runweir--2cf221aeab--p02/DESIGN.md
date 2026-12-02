# P02 · Runweir / 漂移下的在线事件时间排序

已登记的历史实验约定；实验使用以下预定条件。
负责人 /root/p02。研究 F/G。单流事件顺序与传输延迟变化造成输出等待和迟到损失。向实验台提交按到达次序排列的事件，检视提前封闭时间前缀怎样影响永久旁路事件的数量、缓冲峰值与发布等待，并找出分布突变后的反例。与登记 91 33bd978d/P11 的手动水位、窗口聚合、重发和快照区别为本项目因果估计算法和逐事件有序发布。此前外排序成段提案在登记前与 a27f6d49/P02 发现重合，保存于 P02-original-proposal.md。

## 事前约定

整数事件时刻 t，到达时刻 a 非递减，重复时刻以行号稳定排序。单分区，边界 W 为 exclusive（t<W 旁路；堆中 t<W 发布），输入终止排空。先用旧边界判迟到，再从所有输入（包括已迟到样本）测 d=max(0,历史最大t−当前t)；用末 Wn=64 项的最近秩经验分位数选择安全余量，固定规则始终使用固定 D；边界只能前进。记录每行的边界与缓冲深度、发布/旁路、发布等待（到达时间轴）及 EOF 排空数。按同条事件轨迹对照，报告95分位等待和峰值占用。关闭前缀无法回退与分布突变的短期样本饥饿是两个困难。无分布假设就不承诺绝对零丢弃。在线策略只用已经到达的样本，全知排序仅用于校验。
 
H1 在抖动从低到高再回落的合成时序，相比固定 D=8，q=.95 Wn=64 的策略在至少8/10个种子减少迟到总数；H2 相比固定 D=32，同一策略在至少8/10个种子降低等待 p95 且迟到率增加不超过 2 个百分点；任一门槛未达即记录相应假设未获支持。事前固定每轨迹 1200 项、事件时刻 0..1199，三等长阶段独立均匀整数延迟上界 [4,48,4]，以传输完成时刻排序。对照工况为恒定 4、恒定48、有规律的孤立超长延迟及相同时间戳突发，种子 0..9。指标覆盖完整轨迹与突变后首64个到达，防止总体平均掩盖恢复过程。边界样本验证 t==W 与同刻稳定性，输入分解守恒、输出单调、不可回退，并给出可复验的短反例。依赖 Python 标准库与本地可写目录。

## 已实际阅读 2026-12-01 UTC

* Flink Generating Watermarks 的 bounded-out-of-orderness 实例以已观测最大时间戳减固定余量发布。其周期触发、多分区停滞与下游全局水位超出单源实验范围。[官方文档](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/event-time/generating_watermarks/)
* Beam Programming Guide 9.4.2 区分越过水位后的窗口更新与丢弃。我们提供原事件旁路可核对损失，使用逐事件有序发布，未实现窗口订正。[官方文档](https://beam.apache.org/documentation/programming-guide/#handling-late-data)
* Spark Structured Streaming Guide 的 Semantic Guarantees 讨论固定延迟下的单向保证以及超界事件可能仍被处理。受此启发分开量化等待和实测损失；实验具体采用确定性 exclusive cutoff。[官方文档](https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html#semantic-guarantees-of-aggregation-with-watermarking)

独立备选 Contour Ledger 的精确溢出口方案保持原准备稿描述。
