# P11 可交换词堆 · 独立复验汇总

源码冻结提交 [95737e4140ec](https://github.com/juglanshutao-sudo/codex-random/tree/95737e4140ec2d97a4e898fb6306d310e7522bbc/commutation-heap--7f16ad890e--p11)。下列独立报告分别载明其实际检出的快照、操作和结论。后续汇总仅登记审查事实。

**通过范围。** 按独立关系交换相邻事件，回放自写路径并定位第一个非法交换在原日志的位置。6,696 条用户路径中 1,344 条合法，其余 5,352 条首错位置与对照一致。

**可核实的边界。** 只处理有限词与固定独立关系。

|独立职责|初审发现|修订后复验|
|---|---|---|
|算法、输入与重开|[V1](P11-system-v1.md)|[冻结版复验](P11-system-final.md)|

[阶段与复现](../../../../commutation-heap--7f16ad890e--p11/STAGES.md) · [项目源码及运行方法](../../../../commutation-heap--7f16ad890e--p11/README.md)
