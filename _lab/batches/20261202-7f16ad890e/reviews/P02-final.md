# P02 双发队列 · 独立复验汇总

源码冻结提交 [6139dbf926a9](https://github.com/juglanshutao-sudo/codex-random/tree/6139dbf926a92273af8afea07ba01fe769daeb22/replica-queue-lab--7f16ad890e--p02)。下列独立报告分别载明其实际检出的快照、操作和结论。后续汇总仅登记审查事实。

**通过范围。** 让两个服务台竞速处理同一任务，用同一到达轨迹衡量延迟和机器工时。相同零 Pearson 相关的两种依赖结构，在负载 .65 时使平均响应差反号。

**可核实的边界。** 同步双机、指数边际和即时取消；近临界百万件窗口仍精度不足。

|独立职责|初审发现|修订后复验|
|---|---|---|
|研究问题与文献|[V1](P02-question-v1.md)|[冻结版复验](P02-question-final.md)|
|方法、数据与对照|[V1](P02-method-v1.md)|[冻结版复验](P02-method-final.md)|
|独立复现与反例|[V1](P02-reproduction-v1.md)|[冻结版复验](P02-reproduction-final.md)|

[阶段与复现](../../../../replica-queue-lab--7f16ad890e--p02/README.md) · [项目源码及运行方法](../../../../replica-queue-lab--7f16ad890e--p02/README.md)
