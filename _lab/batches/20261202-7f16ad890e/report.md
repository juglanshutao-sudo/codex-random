# 20261202-7f16ad890e · 项目与证据入口

本批采用 create_batch。下表标明每项最近冻结的阶段；目录中的 README 介绍用法、参照、验证与局限。

|槽位|项目与类别|用户可体验的机制|已核实状态与演示|
|---|---|---|---|
|P01|[静音刻线 QuietRail](../../../quietrail--7f16ad890e--p01/README.md) · F|对同一安静波形开关TPDF、误差反馈；分频带、闲置线与削顶配对对照|V1 已冻结 · [演示](../../../quietrail--7f16ad890e--p01/results/spectra.png)|
|P02|[双发队列](../../../replica-queue-lab--7f16ad890e--p02/README.md) · F|两台FCFS并行取先完成即取消，共享潜在服务样本和到达，扫描相关性|V1 已冻结 · [演示](../../../replica-queue-lab--7f16ad890e--p02/evidence/latency-grid.svg)|
|P03|[重复测量一致性账本](../../../repeatability-ledger--7f16ad890e--p03/README.md) · F|模拟双仪表差值，对照行与簇抽样，区分信息性重复和等权目标|V1 已冻结 · [演示](../../../repeatability-ledger--7f16ad890e--p03/evidence/reference/coverage.png)|
|P04|[夜窗寻周期](../../../night-window--7f16ad890e--p04/README.md) · F|限制逐频搜索预算，比较浮动均值与插值周期图的真频回收和日混叠|V1 已冻结 · [演示](../../../night-window--7f16ad890e--p04/results/recovery.png)|
|P05|[站序往返](../../../cf-ragged-repack--7f16ad890e--p05/README.md) · C|CF contiguous/indexed ragged转换，保留逆置换与布局元数据，校验后恢复|V1 已冻结 · [演示](../../../cf-ragged-repack--7f16ad890e--p05/examples/weather-stream.nc)|
|P06|[书价属地审计](../../../onix-offer-audit--7f16ad890e--p06/README.md) · C|沿ONIX市场/供应商/价格解析时间和属地，输出证据、潜在冲突与未知|V1 已冻结 · [演示](../../../onix-offer-audit--7f16ad890e--p06/evidence/winter.txt)|
|P07|[版权段落地图](../../../dep5-atlas--7f16ad890e--p07/README.md) · C|解释DEP5 Files模式的顺序覆盖、遗漏和遮蔽，模拟修改的版权归属差异|V1 已冻结 · [演示](../../../dep5-atlas--7f16ad890e--p07/demo/reroll.txt)|
|P08|[连字光标尺](../../../caret-folio--7f16ad890e--p08/README.md) · C|读真实OpenType GDEF LigCaretList和GSUB连字来源；定位缺失/歧义并给出字形级证据|V1 已冻结 · [演示](../../../caret-folio--7f16ad890e--p08/evidence/arabic.txt)|
|P09|[余温窑室](../../../annealing-room--7f16ad890e--p09/README.md) · B|相邻工位热传递、有限隔板、分阶段冷却与每块玻璃的应力阈值构成回合玩法|V1 已冻结 · [演示](../../../annealing-room--7f16ad890e--p09/index.html)|
|P10|[浮墨水盘](../../../ink-basin--7f16ad890e--p10/README.md) · A|用逆映射回溯墨滴与梳齿变形，保存可编辑操作和可复现图像|V1 已冻结 · [演示](../../../ink-basin--7f16ad890e--p10/index.html)|
|P11|[可交换词堆](../../../commutation-heap--7f16ad890e--p11/README.md) · G|以字母的对称独立关系建依赖堆并计算Cartier–Foata分层正规形，等价时构造相邻合法交换见证，不等价时返回冲突投影|V1 已冻结 · [演示](../../../commutation-heap--7f16ad890e--p11/examples/equivalent.report.json)|
|P12|[汇合点卡农](../../../convergence-score--7f16ad890e--p12/README.md) · D|按各声部速度曲线对乐拍积分、反演时间，在指定乐句锚点对齐，输出带证据的事件表和真实演奏文件|V1 已冻结 · [演示](../../../convergence-score--7f16ad890e--p12/demo/audition.wav)|
|P13|[同伴轮换证明簿](../../../roommate-rotations--7f16ad890e--p13/README.md) · G|Irving两阶段删表与显式轮换跟踪，独立穷举/阻塞对检验|V1 已冻结 · [演示](../../../roommate-rotations--7f16ad890e--p13/evidence/demo.txt)|
|P14|[余数还原簿](../../../residue-fraction--7f16ad890e--p14/README.md) · G|CRT逐步累积残数与模积，以有界扩展欧几里得恢复有理数，独立互素/一致性/唯一性证书与保留模数检验|V1 已冻结 · [演示](../../../residue-fraction--7f16ad890e--p14/evidence/negative.certificate.json)|
|P15|[巡边卷轴](../../../route-spool--7f16ad890e--p15/README.md) · G|奇点最短路精确配对增广并构造保留边ID的欧拉巡回，给出成本分解|V1 已冻结 · [演示](../../../route-spool--7f16ad890e--p15/evidence/v1/quay.plan.json)|
|P16|[藏脊诗排字台](../../../spine-compositor--7f16ad890e--p16/README.md) · D|动态规划选取递增原句词位，支持50/100% mesostic 禁字约束并保留每个字的出处|V1 已冻结 · [演示](../../../spine-compositor--7f16ad890e--p16/examples/soundings.txt)|

[选题依据与登记](discovery.md) · [批次复跑](reproduction.md) · [实际评审报告](reviews/)
