# P08 连字光标尺 · 独立复验汇总

源码冻结提交 [4d7e013be6a6](https://github.com/juglanshutao-sudo/codex-random/tree/4d7e013be6a6a35f20c8d94c99f348fcaf37ff3d/caret-folio--7f16ad890e--p08)。下列独立报告分别载明其实际检出的快照、操作和结论。后续汇总仅登记审查事实。

**通过范围。** 读出字体连字光标，在指定字重将 GDEF 变体引用与 HarfBuzz 的实际输出对照。原创变体字体的 fi 光标从 300 移到 360、380 设计单位；独评交叉测了七个轴点。

**可核实的边界。** 输出为指定方向的字形坐标；屏幕选区取决于应用。

|独立职责|初审发现|修订后复验|
|---|---|---|
|格式与互操作|[V1](P08-format-v1.md)|[冻结版复验](P08-format-final.md)|

[阶段与复现](../../../../caret-folio--7f16ad890e--p08/docs/iterations.md) · [项目源码及运行方法](../../../../caret-folio--7f16ad890e--p08/README.md)
