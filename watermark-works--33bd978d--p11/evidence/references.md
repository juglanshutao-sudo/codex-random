# 工作流依据与系统参照

2026-12-01 UTC 通过网页检索并阅读以下官方文档正文。在本机运行的是本项目两个执行器，三个参照均为文档调研。

|参照与实际阅读的位置|直接观察|本实验的做法与差距|
|---|---|---|
|[Apache Beam Programming Guide §§8.4, 9.1, 9.4](https://beam.apache.org/documentation/programming-guide/#event-time-triggers)|指南用计费流程示范在月末触发，迟到记录到达时订正账单；并区分按事件时间与处理时间触发|保留由迟到事件触发的累计订正，增加可手算的 revision。引擎只实现一次水位首次出数和逐事件订正，没有 Beam 的组合触发器与并行 runner。|
|[Apache Flink Windows](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/operators/windows/#allowed-lateness) 与 [State Persistence](https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/stateful-stream-processing/#state-persistence)|窗口生命周期文档展示延迟宽限、仍可重发的结果以及迟到旁路。状态文档把操作状态与输入位置一起写入 checkpoint，重启后重放后缀。|同进程内精确记录键窗、版本、水位和输入位置。在同一目录原子发布一段输出和可恢复的断点；跨分区 barrier、协调器和远端事务 sink 属于 Flink 更大的系统范围。|
|[Apache Kafka Streams TimeWindows 4.0 API](https://kafka.apache.org/40/javadoc/org/apache/kafka/streams/kstream/TimeWindows.html#ofSizeAndGrace(java.time.Duration,java.time.Duration))|查阅固定窗口由时间原点对齐及 ofSizeAndGrace 的截止值规则，文档同时区分 tumbling、hopping。|明确定义左闭右开与水位达到末端加宽限时退休，并可用负时间测试对齐。这里的水位完全由输入控制，Kafka Streams 的 stream-time 计算与本实验的显式水位规则有别。|

## 使用情境与可证伪问题

教学场景设为学习者核对两个闸口和一个延迟上报闸口的净增计数。Beam 计费例展示了先发布再纠正的实际工作流。本项目推断使行号、版本和水位可见有助于讲解该规则，没有开展用户访谈或可用性研究。

特别难以检查的是水位恰等于末端或过期值、窗口跨多个边界、以及恢复一个已经发射但仍接收补数的窗口。假设是单分区在任意输入切点恢复，所生成的每个有序输出记录以及最终状态均与连续执行相同。基线为离线按窗口及到达位置重构的 oracle，加手算边界样本。自变量包含键、负时间、乱序程度、水位、窗口宽度、宽限与切点。比较窗标识、触发行、phase、revision、count、total 与过期记录；任一差异即为反例。已覆盖种子和输入规模可从测试复现，有限实验不能证明全部轨迹。性能实验仅测量一段有大量未到期窗口的水位循环。
