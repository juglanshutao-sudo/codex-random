# 开发与恢复记录

本批使用同一套稳定槽位。可从下表所列提交检出阶段源码、输入样例和原始实验结果。评审与复验文件在批次的 reviews 目录。

|项目|登记内容|已固定的代码阶段|
|---|---|---|
|P01 ClockScatter|重叠及不重叠 Allan 方差的偏差、跨试验方差及独立样本解释|[V1 working release 07b2be2](https://github.com/juglanshutao-sudo/codex-random/tree/07b2be2696c6ce34ac3fcd86c9f4abd2da32c748/clock-scatter--55f5--p01)|
|P02 TurnWitness|带误差界的方向过滤器与二进制有理数行列式预言机|[V1 working release 9b88918](https://github.com/juglanshutao-sudo/codex-random/tree/9b889187545ba06bc5861384ac01005fdb22b71a/turn-witness--55f5--p02)|
|P03 DecayBench|倒向积分和尾部噪声补偿对衰减斜率的影响|[V1 working release 1f6b167](https://github.com/juglanshutao-sudo/codex-random/tree/1f6b1678644084cf335b54b1dc32eec0899eeb1f/decay-bench--55f5--p03)|
|P04 SeatForge|延迟接受和即时接受的配对试验，改变单个志愿次序并审核真实偏好下的结果|[V1 working release f843ec1](https://github.com/juglanshutao-sudo/codex-random/tree/f843ec1e91d215313b5f676cd75ed59bdec72b54/seat-forge--55f5--p04)|
|P05 LogStride|对 WRAP、空值哨兵、升降深度和实测步长关联解析|[V1 working release af5126e](https://github.com/juglanshutao-sudo/codex-random/tree/af5126e7eea30f0f1869d3bb04a95d8fc14e407e/log-stride--55f5--p05)|
|P06 MeterWalk|按 divisions、backup、forward、和弦及变拍重建多声部时间线|[V1 working release 4694fb6](https://github.com/juglanshutao-sudo/codex-random/tree/4694fb6992e10ad1784048eec902bfcf78a8cd7a/meter-walk--55f5--p06)|
|P07 AscenderScope|遍历复合字形轮廓边界并对照 hhea、OS/2 的垂直度量|[V0 contour feasibility 6e87692](https://github.com/juglanshutao-sudo/codex-random/tree/6e876927e97a023d16c94140db52451bd59ad3e9/ascender-scope--55f5--p07)|
|P08 LicenseFork|保留 AND、OR、WITH 语义的选择证书，逐包给出可行分支及无法决定的原因|已登记，尚无列入本表的代码版本|
|P09 Quarterfall|按固定转向稳定压实每条线，在沉降前后按显式规则判胜，考虑双赢与无可落位并回放|[V0 stable compaction a625e44](https://github.com/juglanshutao-sudo/codex-random/tree/a625e4415c1eac42f8bdc31f30ef5ccd541f61b7/quarterfall--55f5--p09)|
|P10 KerfNest|相配面边用互补奇数指接，补偿锯缝并排版真实尺寸切割图|已登记，尚无列入本表的代码版本|
|P11 Flip Register|索引色像素帧时间线和前帧叠加，独立检验导出顺序与速度|已登记，尚无列入本表的代码版本|
|P12 Mirror Folio|多边形台球边界事件求交，累积反射路径构图并记录奇异顶点|已登记，尚无列入本表的代码版本|
|P13 Trace Lantern|对有限轨迹反向计算强 next、until、always、eventually 等子式真值并抽取有限见证|已登记，尚无列入本表的代码版本|
|P14 UnitQuill|表达式量纲约束转有理系数线性方程，输出冲突来源及自由度|已登记，尚无列入本表的代码版本|
|P15 Cultivar Desk|分层独立训练、校准、测试，按类保序的 conformal 概率秩输出候选集合和各类覆盖|已登记，尚无列入本表的代码版本|
|P16 Cam Folio|由升停回程运动律构成位移导数及滚子包络，检出接触曲率风险|已登记，尚无列入本表的代码版本|

## 复现与继续

按阶段提交打开对应项目 README，使用各项目相对路径的运行命令。本地工作树可用 git log -- 路径 核对历史。每项在锁定代码版本后接受独立复验，四项研究分别完成文献、实现与反例复现三方面审查。未有通过记录的项目仍在研发。

[批次展示](README.md) · [环境与选题事务](environment.md) · [立项和备选](discovery.md)
