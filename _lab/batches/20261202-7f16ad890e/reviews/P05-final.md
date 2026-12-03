# P05 站序往返 · 独立复验汇总

源码冻结提交 [cd6a07736395](https://github.com/juglanshutao-sudo/codex-random/tree/cd6a077363956eb3eab201aed328a2bff675a97b/cf-ragged-repack--7f16ad890e--p05)。下列独立报告分别载明其实际检出的快照、操作和结论。后续汇总仅登记审查事实。

**通过范围。** 把实时交错的站点 NetCDF 按站归档，再恢复原次序和变量。NCAS 的 4 站 24 条记录 gzip 往返后，7 个变量相同，并检查了损坏的压缩流。

**可核实的边界。** 支持 README 列明的 NetCDF-3 timeSeries 编码。

|独立职责|初审发现|修订后复验|
|---|---|---|
|格式与互操作|[V1](P05-format-v1.md)|[冻结版复验](P05-format-final.md)|

[阶段与复现](../../../../cf-ragged-repack--7f16ad890e--p05/evidence/stages.md) · [项目源码及运行方法](../../../../cf-ragged-repack--7f16ad890e--p05/README.md)
