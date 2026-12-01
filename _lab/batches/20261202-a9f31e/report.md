# 自主研发实验室 · 批次 20261202-a9f31e

合格交付 **11/16**。其中探索研发 4 项，有真实需求依据并通过验收 5 项。类别 A 到 G 均有立项。

主智能体使用 6 个子任务并发槽，项目开发、交叉评审与修正按实有容量分波。研究项目的三种审查职责分别是文献与问题设定、方法与实现、独立复现与反例。项目内的原始输出、版本、设计与评审记录提供具体依据。

[批次登记、机制和归属](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-a9f31e) · [选题依据与避重过程](discovery.md) · [全仓作品目录](../../catalog/README.md) · [工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-a9f31e)

|槽位|项目与类别|操作与机制|交付状态|可核查的版本与材料|
|---|---|---|---|---|
|P01|[辐射冷却时间 · Radiant Rest](../../../radiant-rest--a9f31e--p01/) · F|Stefan-Boltzmann 非线性积分与固定线化传热系数的偏差，检验温差范围与反例|完成|[70f392c1](https://github.com/juglanshutao-sudo/codex-random/commit/70f392c14ef265be29d043d7b0ea203a3b7f1289) · [体验](../../../radiant-rest--a9f31e--p01/evidence/midpoint.png) · [评审](../../../radiant-rest--a9f31e--p01/docs/review.md) · [迭代](../../../radiant-rest--a9f31e--p01/ITERATIONS.md)|
|P02|[循环谱与测量刻度 · Cycle Amplitude](../../../cycle-amplitude--a9f31e--p02/) · F|四点/栈式雨流循环与量化前后幅值幂和对照，保留半循环并扫描分辨率|完成|[6f53d5bd](https://github.com/juglanshutao-sudo/codex-random/commit/6f53d5bd378ac092d4a30dcbda9f0243bdddd2f0) · [体验](../../../cycle-amplitude--a9f31e--p02/evidence/resolution.png) · [评审](../../../cycle-amplitude--a9f31e--p02/docs/review.md) · [迭代](../../../cycle-amplitude--a9f31e--p02/docs/stages.md)|
|P03|[预约回填实验 · Backfill Lane](../../../backfill-lane--a9f31e--p03/) · F|多处理槽的 EASY backfill 对照严格 FIFO，按请求宽度和时长进行离散事件预约仿真|完成|[d04af2c5](https://github.com/juglanshutao-sudo/codex-random/commit/d04af2c506c9d1646d9136c038a227808b5e60f6) · [体验](../../../backfill-lane--a9f31e--p03/evidence/follower-grid.png) · [评审](../../../backfill-lane--a9f31e--p03/docs/review.md) · [迭代](../../../backfill-lane--a9f31e--p03/docs/iterations.md)|
|P04|[墨点预算 · Ink Budget](../../../ink-budget--a9f31e--p04/) · F|Bayer 与误差扩散策略的密度、边缘与方向指标|完成|[7c01d24d](https://github.com/juglanshutao-sudo/codex-random/commit/7c01d24d7886123bebe197ee45a124aa6a9cdfc2) · [体验](../../../ink-budget--a9f31e--p04/evidence/default/plate.png) · [评审](../../../ink-budget--a9f31e--p04/docs/review.md) · [迭代](../../../ink-budget--a9f31e--p04/docs/iterations.md)|
|P05|[单声道折叠检查 · Mono Fold](../../../mono-fold--a9f31e--p05/) · C|分窗 Mid/Side 能量、声道相关性及导出同一时间范围的单声道试听|完成|[cd6ebfc0](https://github.com/juglanshutao-sudo/codex-random/commit/cd6ebfc06441634647fd82ef71e8cb600fdc4420) · [体验](../../../mono-fold--a9f31e--p05/examples/audition.wav) · [评审](../../../mono-fold--a9f31e--p05/docs/review.md) · [迭代](../../../mono-fold--a9f31e--p05/evidence/iterations.md)|
|P06|[翻译记忆检索 · TM Concord](../../../tm-concord--a9f31e--p06/) · C|TMX 混合内容的源目标配对与语言方向、精确词短语/模糊检索、来源定位|完成|[218ccd5a](https://github.com/juglanshutao-sudo/codex-random/commit/218ccd5a3fe5b07b5f234f55db2c3a949b1d0c88) · [体验](../../../tm-concord--a9f31e--p06/evidence/real.json) · [评审](../../../tm-concord--a9f31e--p06/docs/review.md) · [迭代](../../../tm-concord--a9f31e--p06/evidence/iterations.md)|
|P07|[Variant Folio · 见证读本与校勘表](../../../variant-folio--a9f31e--p07/) · C|解释 TEI critical apparatus 的 lemma/reading/witness 列表，构建多见证并列文本|完成|[e4e50f18](https://github.com/juglanshutao-sudo/codex-random/commit/e4e50f18118f09867fb8bcdf259347ff7bc95f5c) · [体验](../../../variant-folio--a9f31e--p07/evidence/chaucer-comparison.json) · [评审](../../../variant-folio--a9f31e--p07/docs/review.md) · [迭代](../../../variant-folio--a9f31e--p07/evidence/iterations.md)|
|P08|[Score Tie · 瑞士制同分复核](../../../score-tie--a9f31e--p08/) · C|根据实际对局和结果重算 Buchholz、Sonneborn-Berger 和逐局贡献|完成|[9c5bb00c](https://github.com/juglanshutao-sudo/codex-random/commit/9c5bb00c2676966d70d2e1f9e314c6e827145cba) · [体验](../../../score-tie--a9f31e--p08/evidence/v3-published-check.txt) · [评审](../../../score-tie--a9f31e--p08/docs/review.md) · [迭代](../../../score-tie--a9f31e--p08/evidence/v3-reconciliation.md)|
|P09|[封路棋 · Countermarch](../../../countermarch--a9f31e--p09/) · B|棋子移动后将格子变为障碍的隔离博弈、对弈搜索|完成|[85c5e4f9](https://github.com/juglanshutao-sudo/codex-random/commit/85c5e4f96390daed68d50df5704af4ac8e247f0e) · [体验](../../../countermarch--a9f31e--p09/index.html) · [评审](../../../countermarch--a9f31e--p09/docs/review.md) · [迭代](../../../countermarch--a9f31e--p09/ITERATIONS.md)|
|P10|[边色图块工坊 · Edge Quilt](../../../edge-quilt--a9f31e--p10/) · D|共享边约束传播和带回溯求解、固定种子可再现，矛盾可定位|完成|[a1d8c7e5](https://github.com/juglanshutao-sudo/codex-random/commit/a1d8c7e54e7e047407902dafcdd571b830127c69) · [体验](../../../edge-quilt--a9f31e--p10/index.html) · [评审](../../../edge-quilt--a9f31e--p10/docs/review.md) · [迭代](../../../edge-quilt--a9f31e--p10/README.md)|
|P11|[书架邻居 · Shelf Neighbor](../../../shelf-neighbor--a9f31e--p11/) · E|物品共现的收缩余弦邻居模型与贡献账目、冷启动回退、时间切分|审查中|[efbf052b](https://github.com/juglanshutao-sudo/codex-random/commit/efbf052bfd38a1c051db1a96b5ab72258b94b22c)|
|P12|[区间分位索引 · Quantile Weft](../../../quantile-weft--a9f31e--p12/) · G|坐标压缩、wavelet matrix 逐层稳定重排、位向量 rank 和区间下映|审查中|[6ef9945d](https://github.com/juglanshutao-sudo/codex-random/commit/6ef9945d1817c9e3401f46aa6205a2681ea75d7c)|
|P13|[条带复原 · Stripe Salvage](../../../stripe-salvage--a9f31e--p13/) · G|GF256 上的系统型 Reed–Solomon 擦除码、分片摘要和重组|审查中|[f7cb96a5](https://github.com/juglanshutao-sudo/codex-random/commit/f7cb96a500f846dcd30bffeb7855260931b34348)|
|P14|[毛刺时序台 · Hazard Relay](../../../hazard-relay--a9f31e--p14/) · G|事件堆、同步事件分批、惯性延迟与传输延迟比较|审查中|[e11aa1a3](https://github.com/juglanshutao-sudo/codex-random/commit/e11aa1a3582ef55303f0b095bc3e06c6372d54f0)|
|P15|[暗流墩牌 · Undertow Tricks](../../../undertow-tricks--a9f31e--p15/) · B|两人墩牌、领出跟牌限制、回合间秘密负分目标与受限信息对手推演|审查中|[fca454c8](https://github.com/juglanshutao-sudo/codex-random/commit/fca454c8311b593ca2cae56d5ecb84a49c1e968c)|
|P16|[波光灯室 · Ripple Lantern](../../../ripple-lantern--a9f31e--p16/) · A|根据水面法线折射光线，在底面累积光通量形成可复现焦散纹理|完成|[126710d5](https://github.com/juglanshutao-sudo/codex-random/commit/126710d5385292e98306289a4a3202fb0349520a) · [体验](../../../ripple-lantern--a9f31e--p16/index.html) · [评审](../../../ripple-lantern--a9f31e--p16/docs/review.md) · [迭代](../../../ripple-lantern--a9f31e--p16/docs/iterations.md)|

在专属工作分支保存各版后，主智能体从当时最新 main 合并、重新生成公共索引并读回远端。工作分支保存和研发达标分别核对。逐项目操作步骤在各自 README。

本批核验脚本可在仓库根目录执行：

`python _lab/batches/20261202-a9f31e/verify.py`
