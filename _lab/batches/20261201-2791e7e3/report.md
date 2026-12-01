# 批次 20261201-2791e7e3 · 项目与验收状态

每个源码目录自带独立运行说明。下表统计实际冻结版和审查进度；工程通过与远端保存分别核对。

| 槽位 / 名称 | 机制 | 类别 | 项目状态 | 演示或输出 |
| --- | --- | --- | --- | --- |
| P01 [Foldback Bench 折返音台](../../../foldback-bench--2791--p01/) | 带限窗化核相对线性插值的通带与混叠逐频证伪 | F | V3 · 独立复验中 | [打开](../../../foldback-bench--2791--p01/results/bandwidth.png) |
| P02 [库容的代价](../../../storage-foresight--2791--p02/) | 有限水量格点的预知上界与预测、因果储备策略同目标比较 | F | V3 · 独立复验中 | [打开](../../../storage-foresight--2791--p02/evidence/tradeoffs.png) |
| P03 [归并账本](../../../run-merge-atlas--2791--p03/) | 精确枚举与广义最短优先、顺序策略比较写放大与最大深度 | G | V3 · 独立复验中 | [打开](../../../run-merge-atlas--2791--p03/evidence/v3-replay-study.json) |
| P04 [失温空窗](../../../gap-thermograph--2791--p04/) | 保持、线性、形状保持分段曲线求交及同观测异真值下界 | F | V3 · 独立复验中 | [打开](../../../gap-thermograph--2791--p04/evidence/v1/figure.png) |
| P05 [暗房试条账](../../../stopstrip-ledger--2791--p05/) | 几何挡位量化到秒表刻度，以真实遮盖序列积分纸区剂量 | C | V3 · 独立复验中 | [打开](../../../stopstrip-ledger--2791--p05/examples/thirds.svg) |
| P06 [合唱分谱台](../../../choir-rehearsal--2791--p06/) | 处理声部游标回退和和弦时值，将目标音符写入 SMF | C | V3 · 独立复验中 | [打开](../../../choir-rehearsal--2791--p06/demo/section-b/lane-001.mid) |
| P07 [航迹对钟簿](../../../nmea-fixbook--2791--p07/) | 检查语句校验和，把 GGA 和 RMC 的 UTC 时刻、日期跨午夜配对，保留无效或冲突的固定解 | C | V1 · 独立审查中 | [打开](../../../nmea-fixbook--2791--p07/demo/midnight/fixes.geojson) |
| P08 [家谱证据链](../../../kinship-trail--2791--p08/) | 解析层级及家族双向指针，以亲子或配偶有类型边枚举最短关系链，保留行号和收养限定 | C | V1 · 独立审查中 | [打开](../../../kinship-trail--2791--p08/evidence/remarriage.txt) |
| P09 [滑架信号](../../../carousel-shift--2791--p09/) | 周期错位、有限动作和可证最短解的货物交接 | B | V1 · 独立审查中 | [打开](../../../carousel-shift--2791--p09/evidence/desktop.png) |
| P10 [冰湖测线](../../../floe-survey--2791--p10/) | 一次性冰边消耗、返程补给和带奖赏的绕路选择，离线回放 | B | V1 · 独立审查中 | [打开](../../../floe-survey--2791--p10/fieldbook.pdf) |
| P11 [日迹底片](../../../solar-emulsion--2791--p11/) | 逐时求太阳高度方位投影到固定相机，按每日云隙累积光化密度形成可复现的影像 | A | V1 · 独立审查中 | [打开](../../../solar-emulsion--2791--p11/plates/01-dry-dock/positive.png) |
| P12 [关系分解台](../../../dependency-chase--2791--p12/) | 属性闭包、候选键和多表 tableau chase，区别无损连接与依赖保持并给出证书 | G | V3 · 独立复验中 | [打开](../../../dependency-chase--2791--p12/evidence/v3/witness.json) |
| P13 [舍入显微镜](../../../rounding-microscope--2791--p13/) | 精确有理中间数、由整数舍入生成 FP8 位型，对次正规/溢出/中点给出证书 | G | V1 · 独立审查中 | [打开](../../../rounding-microscope--2791--p13/evidence/top-midpoint.json) |
| P14 [分度轮手册](../../../geneva-motion--2791--p14/) | 根据销钉几何计算啮入啮出、从动轴角位移与速度加速度，跨周期保持槽序 | F | V1 · 独立审查中 | [打开](../../../geneva-motion--2791--p14/examples/four-slot/plate.png) |
| P15 [分轨试音台](../../../stem-dictionary--2791--p15/) | 从示范音谱学习非负字典，分帧非负激活估计和相位掩蔽重建，记录能量与模糊分配 | E | V1 · 独立审查中 | [打开](../../../stem-dictionary--2791--p15/evidence/v1/bench/round/reed.wav) |
| P16 [柱镜校样台](../../../lenticular-proof--2791--p16/) | 亚像素栅距与相位驱动的列采样，分离视角重读校验 | D | V1 · 独立审查中 | [打开](../../../lenticular-proof--2791--p16/demo/contact.png) |

16/16 个槽位已登记并由各自负责人完成 V1。完整交付计数在最终远端和复验核对后结算。

[候选比较与登记回执](discovery.md) · [环境、编排与恢复](execution.md)
