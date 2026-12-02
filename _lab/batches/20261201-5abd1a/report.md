# 第 5abd1a 批 · 16 项交付

四项研究均有预注册问题、原始结果及三名独立评审。其中两项主假设在声明范围内获得支持，两项被反驳。四项作为完整实验计入交付。

先打开 Isotope Urn 玩一轮，用 GlyphKiln 改一张海报，再听 FugueDeck 的三声部成曲。数值实验可从 ChordError 开始，图中给出了自适应细分改善误差和增大误差的两条曲线。

|槽位 / 使用说明|类别|结果与机制|演示或证据|独立评审|
|---|---|---|---|---|
|P01 [PhaseWalk](../../../phase-walk--5abd1a--p01/README.md)|工程科研|567 个预注册条件。近共振 36/36，最小 RMSE 比 4.51；加密失谐扫描得到误差反转区间。|[查看](../../../phase-walk--5abd1a--p01/evidence/boundary.png)|[method](reviews/p01-method.md) · [question](reviews/p01-question.md) · [repro](reviews/p01-repro.md)|
|P02 [RankRibbon](../../../rank-ribbon--5abd1a--p02/README.md)|基础系统|4,608 次分位查询。升序双区域流的最大秩误差为 511，蓄水池中位数为 125；预注册假设被反驳。|[查看](../../../rank-ribbon--5abd1a--p02/evidence/primary/cells.csv)|[method](reviews/p02-method.md) · [question](reviews/p02-question.md) · [repro](reviews/p02-repro.md)|
|P03 [HeatLedger](../../../heat-ledger--5abd1a--p03/README.md)|工程科研|108 个单频和 12 个预算条件。检查稳定阈值与最短波扰动；等预算指等数值核扫描。|[查看](../../../heat-ledger--5abd1a--p03/evidence/refinement.png)|[method](reviews/p03-method.md) · [question](reviews/p03-question.md) · [repro](reviews/p03-repro.md)|
|P04 [ChordError](../../../chord-error--5abd1a--p04/README.md)|工程科研|8 段预算下自适应法胜 25、平 38、负 1；64 条随机曲线未达到预注册阈值。|[查看](../../../chord-error--5abd1a--p04/evidence/witness.png)|[method](reviews/p04-method.md) · [question](reviews/p04-question.md) · [repro](reviews/p04-repro.md)|
|P05 [CaptionSplice](../../../caption-splice--5abd1a--p05/README.md)|实用软件|重排五个片段，得到可回溯来源的六条字幕。FFprobe 从 9.75 秒样片中逐条读回。|[查看](../../../caption-splice--5abd1a--p05/examples/highlights.mkv)|[product](reviews/p05-product.md)|
|P06 [WheelMap](../../../wheel-map--5abd1a--p06/README.md)|实用软件|离线核对 wheel 清单和安装路径。真实的 PyJWT 与 jwt 构件有三处异内容冲突和一处同内容双重归属。|[查看](../../../wheel-map--5abd1a--p06/evidence/real-pair.json)|[product](reviews/p06-product.md)|
|P07 [SamLedger](../../../sam-ledger--5abd1a--p07/README.md)|实用软件|在 2,880 条合成记录上用独立逐列算法比较 CIGAR 坐标和覆盖。另检验圆形参考及远端稀疏坐标。|[查看](../../../sam-ledger--5abd1a--p07/docs/references.md)|[product](reviews/p07-product.md)|
|P08 [TariffFold](../../../tariff-fold--5abd1a--p08/README.md)|实用软件|跨本地时钟边界分摊电量。伦敦回拨样例 2 kWh 匀功率计价 £0.70，负载形状未知时范围 £0.40–£1.00。|[查看](../../../tariff-fold--5abd1a--p08/README.md)|[product](reviews/p08-product.md)|
|P09 [FugueDeck](../../../fugue-deck--5abd1a--p09/README.md)|创作工具|三声部原创乐曲可听、可改谱；OpenJDK 从 MIDI 中读回 98 个音符、209 个事件。|[查看](../../../fugue-deck--5abd1a--p09/examples/tide-clock.mp3)|[product](reviews/p09-product.md)|
|P10 [Isotope Urn](../../../isotope-urn--5abd1a--p10/README.md)|游戏|可玩三关推断战役，保存、导出与回放 36 步；枚举检查后验概率与滤镜预测。|[查看](../../../isotope-urn--5abd1a--p10/evidence/final/desktop-play.png)|[product](reviews/p10-product.md)|
|P11 [GlyphKiln](../../../glyph-kiln--5abd1a--p11/README.md)|视觉与交互|编辑替换规则，导出可重开的 SVG 海报与三张对位胶片；Inkscape 实际复核分色。|[查看](../../../glyph-kiln--5abd1a--p11/evidence/final/desktop.png)|[product](reviews/p11-product.md)|
|P12 [UnifyTrace](../../../unify-trace--5abd1a--p12/README.md)|基础系统|求一阶项的最一般合一替换，或给出能够回到输入方程的冲突证据。|[查看](../../../unify-trace--5abd1a--p12/evidence/typecheck.txt)|[product](reviews/p12-product.md)|
|P13 [ParcelVote](../../../parcel-vote--5abd1a--p13/README.md)|工程科研|对精确权重的排序票枚举平票淘汰路径；公开的 68 票实例复算为 37 对 31。|[查看](../../../parcel-vote--5abd1a--p13/evidence/ers22.txt)|[product](reviews/p13-product.md)|
|P14 [SpoolPlan](../../../spool-plan--5abd1a--p14/README.md)|实用软件|从有理时间基生成四种章节输出，实际封装并重开媒体，核对章节和解码音频。|[查看](../../../spool-plan--5abd1a--p14/evidence/delivery/episode.mka)|[product](reviews/p14-product.md)|
|P15 [CellarScript](../../../cellar-script--5abd1a--p15/README.md)|基础系统|可逆栈程序将 [0,1] 变换为 [21,34] 再还原，支持追踪嵌套调用及静态栈高分析。|[查看](../../../cellar-script--5abd1a--p15/evidence/fibonacci-trace.jsonl)|[product](reviews/p15-product.md)|
|P16 [OrbitCover](../../../orbit-cover--5abd1a--p16/README.md)|创作工具|编排可打印的拼板题。《The Tidal Gate》有唯一解；3×20 基准盘有 8 个固定解、2 个对称类。|[查看](../../../orbit-cover--5abd1a--p16/examples/tidal-gate/puzzle.svg)|[product](reviews/p16-product.md)|

## 需求依据与边界

需求配额按六项核定。P05 有剪辑者公开报告的字幕错位问题，P06 有互相覆盖模块的公开 issue 和实际构件。P07 对照比对记录校验及覆盖统计工具的工作流。P08 采用能源供应商公布的分时读数。P13 对照社群排序投票与复算指南，P14 对照 Audacity 标签导出及 FFmpeg 媒体章节工作流。逐项来源与推断见项目说明。研究的合成数据和艺术作品的体验价值单独评估。

## 运行、版本与归属

Linux x86_64、CPython 3.12。浏览器项目用 Chromium 与 Playwright；声音和影像使用 FFmpeg、ffprobe，MIDI 另经 OpenJDK 解码，印刷输出用 Inkscape 栅格化核查。手机采用触屏和视口仿真；打印输出未做纸材与实物墨色校准。

共同登记首次接纳为 [423745d](https://github.com/juglanshutao-sudo/codex-random/commit/423745d37550be7bddb980a685633062058c80a6)，序号 49–64，两次推送竞争的重判记录见[选题取舍](discovery.md)。16 名负责人各自开发一个项目，主智能体统一写 Git，同时最多 6 名子智能体，完成一项后滚动补位。独立任务为四项研究各三项、十二项普通作品各一项，共 24 项；另设清洁检出发布核验。评审者身份、实测条件和修正复验集中在上表，源码与证据绑定见各 project.json。

在包含本批次所有目录的 Linux 检出中，从仓库根目录运行以下命令。依赖及逐项启动方法见各项目 README。

```sh
bash _lab/batches/20261201-5abd1a/verify.sh p01 p02 p03 p04 p05 p06 p07 p08 p09 p10 p11 p12 p13 p14 p15 p16
```

[清洁检出复核](evidence/clean-runs.md) · [批次源码分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-5abd1a) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-5abd1a) · [全库目录](../../catalog/README.md)
