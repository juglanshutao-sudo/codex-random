# 自主研发实验室 · 20261202-a9f31e

**16 个项目全部完成 V3 并通过独立复验。** 四项探索研究分别保留了运行前协议、数据、反例或适用范围；六项按可核查的工作需求验收。覆盖说明书 A–G 七类。

## 建议先体验

- **想玩一局**，打开暗流墩牌，打完第一潮后查看公共记牌簿，再从回放开头对比当时可以推断的牌。[P15 运行方法](../../../undertow-tricks--a9f31e--p15/README.md) · [浏览器运行截图](../../../undertow-tricks--a9f31e--p15/evidence/notebook.png)
- **想亲手复现反例**，在预约回填实验目录运行 `python backfill.py replay examples/follower.csv --capacity 4 --out my-replay`，跟踪队首预约及被牵连的后继作业。[P03 方法、数据与反例](../../../backfill-lane--a9f31e--p03/README.md)
- **想做一张自己的图**，在波光灯室加载蓝晒处方，移动一个波源，再保存处方和 PNG。重开可复现原图。[P16 运行方法](../../../ripple-lantern--a9f31e--p16/README.md) · [蓝晒样张](../../../ripple-lantern--a9f31e--p16/evidence/blue-study.png)

四个交互项目均随源码交付。下载仓库后，在对应项目目录执行下表所列启动命令，再打开终端显示的本机地址。其他项目依赖和样例见各目录 README。

## 项目、机制与受审证据

每项名称链接到源码和 README。“体验”打开样图、实验输出或静态入口。评审索引收录初审反例、处置及冻结版本的终验。

|槽位、类别、状态|项目与核心机制|可以自己核对的结果|证据与收录依据|
|---|---|---|---|
|P01 · F · 完成|[辐射冷却时间 · Radiant Rest](../../../radiant-rest--a9f31e--p01/)。Stefan–Boltzmann 非线性积分与固定线化传热系数的偏差，检验温差范围与反例|在冷却误差图上找出中点线性化偏早和偏晚的位置。3,185 个工况中有 526 个超出 5% 时间容差。|[体验](../../../radiant-rest--a9f31e--p01/evidence/midpoint.png) · [评审](../../../radiant-rest--a9f31e--p01/docs/review.md) · [迭代](../../../radiant-rest--a9f31e--p01/ITERATIONS.md) · [探索协议](../../../radiant-rest--a9f31e--p01/STUDY.md)|
|P02 · F · 完成|[循环谱与测量刻度 · Cycle Amplitude](../../../cycle-amplitude--a9f31e--p02/)。四点/栈式雨流循环与量化前后幅值幂和对照，保留半循环并扫描分辨率|同一组漂移载荷的量化零点平移半格，24 条记录的五次幂损伤代理从全部高估变成全部低估。|[体验](../../../cycle-amplitude--a9f31e--p02/evidence/resolution.png) · [评审](../../../cycle-amplitude--a9f31e--p02/docs/review.md) · [迭代](../../../cycle-amplitude--a9f31e--p02/docs/stages.md) · [探索协议](../../../cycle-amplitude--a9f31e--p02/PROTOCOL.md)|
|P03 · F · 完成|[预约回填实验 · Backfill Lane](../../../backfill-lane--a9f31e--p03/)。多处理槽的 EASY backfill 对照严格 FIFO，按请求宽度和时长进行离散事件预约仿真|重放五个作业，即可看到一次守约的回填把利用率从 90.00% 降到 59.21%。|[体验](../../../backfill-lane--a9f31e--p03/evidence/follower-grid.png) · [评审](../../../backfill-lane--a9f31e--p03/docs/review.md) · [迭代](../../../backfill-lane--a9f31e--p03/docs/iterations.md) · [探索协议](../../../backfill-lane--a9f31e--p03/docs/protocol.md)|
|P04 · F · 完成|[墨点预算 · Ink Budget](../../../ink-budget--a9f31e--p04/)。Bayer 与误差扩散策略的密度、边缘与方向指标|用同一张照片比较四种网点。14 种尺度与观察窗设置中蛇形的误差均小于 Bayer，64 像素宽时单向扩散排首位。|[体验](../../../ink-budget--a9f31e--p04/evidence/default/plate.png) · [评审](../../../ink-budget--a9f31e--p04/docs/review.md) · [迭代](../../../ink-budget--a9f31e--p04/docs/iterations.md) · [探索协议](../../../ink-budget--a9f31e--p04/docs/protocol.md)|
|P05 · C · 完成|[单声道折叠检查 · Mono Fold](../../../mono-fold--a9f31e--p05/)。分窗 Mid/Side 能量、声道相关性及导出同一时间范围的单声道试听|先做宽频扫描，再只查 1200–1600 Hz，能找出被低音掩盖的反相段，并导出对应时间的单声道试听。|[体验](../../../mono-fold--a9f31e--p05/examples/audition.wav) · [评审](../../../mono-fold--a9f31e--p05/docs/review.md) · [迭代](../../../mono-fold--a9f31e--p05/evidence/iterations.md) · [需求依据](../../../mono-fold--a9f31e--p05/evidence/proposal.md)|
|P06 · C · 完成|[翻译记忆检索 · TM Concord](../../../tm-concord--a9f31e--p06/)。TMX 混合内容的源目标配对与语言方向、精确词短语/模糊检索、来源定位|在 LibreOffice 英捷语料查询 Help menu，可从结果定位到原 XML 的 TU 7；子流检索另外保留候选译文顺序。|[体验](../../../tm-concord--a9f31e--p06/evidence/real.json) · [评审](../../../tm-concord--a9f31e--p06/docs/review.md) · [迭代](../../../tm-concord--a9f31e--p06/evidence/iterations.md) · [需求依据](../../../tm-concord--a9f31e--p06/DESIGN.md)|
|P07 · C · 完成|[Variant Folio · 见证读本与校勘表](../../../variant-folio--a9f31e--p07/)。解释 TEI critical apparatus 的 lemma/reading/witness 列表，构建多见证并列文本|比较《巴斯妇人序》的 La 和 Hg 两份见证，直接读出三处有来源定位的拼写差异。|[体验](../../../variant-folio--a9f31e--p07/evidence/chaucer-comparison.json) · [评审](../../../variant-folio--a9f31e--p07/docs/review.md) · [迭代](../../../variant-folio--a9f31e--p07/evidence/iterations.md) · [需求依据](../../../variant-folio--a9f31e--p07/evidence/sources.md)|
|P08 · C · 完成|[Score Tie · 瑞士制同分复核](../../../score-tie--a9f31e--p08/)。根据实际对局和结果重算 Buchholz、Sonneborn-Berger 和逐局贡献|先核对公布的十六个积分与对手分数值，再引入一张争议表，可查到具体棋手和逐轮加数。|[体验](../../../score-tie--a9f31e--p08/evidence/v3-published-check.txt) · [评审](../../../score-tie--a9f31e--p08/docs/review.md) · [迭代](../../../score-tie--a9f31e--p08/evidence/v3-reconciliation.md) · [需求依据](../../../score-tie--a9f31e--p08/evidence/proposal.md)|
|P09 · B · 完成|[封路棋 · Countermarch](../../../countermarch--a9f31e--p09/)。棋子移动后将格子变为障碍的隔离博弈、对弈搜索|回到原棋谱第四手试走两种选择。可以保存新分支，再从另一个标签恢复原先的终局。|[体验](../../../countermarch--a9f31e--p09/index.html) · [评审](../../../countermarch--a9f31e--p09/docs/review.md) · [迭代](../../../countermarch--a9f31e--p09/ITERATIONS.md)|
|P10 · D · 完成|[边色图块工坊 · Edge Quilt](../../../edge-quilt--a9f31e--p10/)。共享边约束传播和带回溯求解、固定种子可再现，矛盾可定位|把地块固定在海岸旁，检查还有哪些边色合法。700 个小型系统与穷举一致，生成结果可重开并导出 SVG。|[体验](../../../edge-quilt--a9f31e--p10/index.html) · [评审](../../../edge-quilt--a9f31e--p10/docs/review.md) · [迭代](../../../edge-quilt--a9f31e--p10/README.md) · [需求依据](../../../edge-quilt--a9f31e--p10/README.md)|
|P11 · E · 完成|[书架邻居 · Shelf Neighbor](../../../shelf-neighbor--a9f31e--p11/)。物品共现的收缩余弦邻居模型与贡献账目、冷启动回退、时间切分|用 52,394 笔匿名借阅做时间切分。留出 5,531 笔中模型命中 40 笔，热度对照 7 笔；可继续按候选可达性核查。|[体验](../../../shelf-neighbor--a9f31e--p11/evidence/strata.json) · [评审](../../../shelf-neighbor--a9f31e--p11/docs/review.md) · [迭代](../../../shelf-neighbor--a9f31e--p11/README.md) · [需求依据](../../../shelf-neighbor--a9f31e--p11/DESIGN.md)|
|P12 · G · 完成|[区间分位索引 · Quantile Weft](../../../quantile-weft--a9f31e--p12/)。坐标压缩、wavelet matrix 逐层稳定重排、位向量 rank 和区间下映|查询子区间的第 k 小，并读出逐层见证。偏斜样本索引从 216,820 降至 108,292 字节，构建耗时上升。|[体验](../../../quantile-weft--a9f31e--p12/evidence/skew.jsonl) · [评审](../../../quantile-weft--a9f31e--p12/docs/review.md) · [迭代](../../../quantile-weft--a9f31e--p12/MEASUREMENTS.md)|
|P13 · G · 完成|[条带复原 · Stripe Salvage](../../../stripe-salvage--a9f31e--p13/)。GF256 上的系统型 Reed–Solomon 擦除码、分片摘要和重组|把缺失、损坏与不可读分片放进同一组，在 40 MiB 地址空间上限下逐字节恢复超过 52 MiB 的文件。|[体验](../../../stripe-salvage--a9f31e--p13/evidence/v3-demo.txt) · [评审](../../../stripe-salvage--a9f31e--p13/docs/review.md) · [迭代](../../../stripe-salvage--a9f31e--p13/ITERATIONS.md)|
|P14 · G · 完成|[毛刺时序台 · Hazard Relay](../../../hazard-relay--a9f31e--p14/)。事件堆、同步事件分批、惯性延迟与传输延迟比较|选定两条数字波形分歧的区间，读出 2 ns 毛刺。真实 GHDL 独立仿真的五组延迟逐沿吻合。|[体验](../../../hazard-relay--a9f31e--p14/evidence/waveform.png) · [评审](../../../hazard-relay--a9f31e--p14/docs/review.md) · [迭代](../../../hazard-relay--a9f31e--p14/NOTES.md)|
|P15 · B · 完成|[暗流墩牌 · Undertow Tricks](../../../undertow-tricks--a9f31e--p15/)。两人墩牌、领出跟牌限制、回合间秘密负分目标与受限信息对手推演|打完两潮十二墩，按任一历史步打开记牌簿。新旧引擎在旧牌局的 108 个回放位置给出相同状态。|[体验](../../../undertow-tricks--a9f31e--p15/index.html) · [评审](../../../undertow-tricks--a9f31e--p15/docs/review.md) · [迭代](../../../undertow-tricks--a9f31e--p15/ITERATIONS.md)|
|P16 · A · 完成|[波光灯室 · Ripple Lantern](../../../ripple-lantern--a9f31e--p16/)。根据水面法线折射光线，在底面累积光通量形成可复现焦散纹理|放置多个波源、改变入射角，保存后重开处方，可逐字节重印同一张 PNG。斜射样本支持比较两种采样法。|[体验](../../../ripple-lantern--a9f31e--p16/index.html) · [评审](../../../ripple-lantern--a9f31e--p16/docs/review.md) · [迭代](../../../ripple-lantern--a9f31e--p16/docs/iterations.md)|

## 启动命令、负责人和审查版本

每位负责人对应同号独立子任务。研究项目的三名评审依次负责问题与文献、方法与实现、独立复现与反例。普通项目列出主评审。16 名负责人在开发之外承担了 24 项正式交叉审查任务，主智能体的补充检查单独记录。

|负责人|从项目目录运行|终版源码|独立评审|
|---|---|---|---|
|P01|`python radiant.py study --out reproduced`|[70f392c14e](https://github.com/juglanshutao-sudo/codex-random/commit/70f392c14ef265be29d043d7b0ea203a3b7f1289)|P05、P06、P11|
|P02|`python cycle_lab.py experiment --out my-experiment`|[6f53d5bd37](https://github.com/juglanshutao-sudo/codex-random/commit/6f53d5bd378ac092d4a30dcbda9f0243bdddd2f0)|P04、P01、P03|
|P03|`python backfill.py replay examples/follower.csv --capacity 4 --out my-replay`|[d04af2c506](https://github.com/juglanshutao-sudo/codex-random/commit/d04af2c506c9d1646d9136c038a227808b5e60f6)|P05、P01、P11|
|P04|`python ink_budget.py study --out my-study`|[7c01d24d78](https://github.com/juglanshutao-sudo/codex-random/commit/7c01d24d7886123bebe197ee45a124aa6a9cdfc2)|P05、P02、P03|
|P05|`python monofold.py scan examples/session.wav -o review.json`|[cd6ebfc064](https://github.com/juglanshutao-sudo/codex-random/commit/cd6ebfc06441634647fd82ef71e8cb600fdc4420)|P06|
|P06|`python3 concord.py examples/CG6400-cs.tmx --from en --to cs -q 'Help menu' --mode phrase`|[218ccd5a3f](https://github.com/juglanshutao-sudo/codex-random/commit/218ccd5a3fe5b07b5f234f55db2c3a949b1d0c88)|P16|
|P07|`python3 variant_folio.py compare examples/chaucer.xml La Hg`|[e4e50f1811](https://github.com/juglanshutao-sudo/codex-random/commit/e4e50f18118f09867fb8bcdf259347ff7bc95f5c)|P06|
|P08|`python3 score_tie.py examples/sepadu.csv --rounds 3 --order BH --compare examples/sepadu-published.csv`|[9c5bb00c26](https://github.com/juglanshutao-sudo/codex-random/commit/9c5bb00c2676966d70d2e1f9e314c6e827145cba)|P16|
|P09|`python3 -m http.server 8000 --bind 127.0.0.1`|[85c5e4f963](https://github.com/juglanshutao-sudo/codex-random/commit/85c5e4f96390daed68d50df5704af4ac8e247f0e)|P13|
|P10|`python3 -m http.server 8000 --bind 127.0.0.1`|[a1d8c7e54e](https://github.com/juglanshutao-sudo/codex-random/commit/a1d8c7e54e7e047407902dafcdd571b830127c69)|P13|
|P11|`python3 evidence/demo.py`|[c215c616ba](https://github.com/juglanshutao-sudo/codex-random/commit/c215c616ba0b7f7fa6d2192399ba4a5720762a35)|P15|
|P12|`python3 weft.py batch evidence/skew.qwf --explain < sample-skew.queries`|[5e2c0da3ca](https://github.com/juglanshutao-sudo/codex-random/commit/5e2c0da3cad995809755f666820e2b5559e4f2b4)|P14|
|P13|`python3 examples/demo.py`|[5b2a774565](https://github.com/juglanshutao-sudo/codex-random/commit/5b2a774565e4d27e66ef4502b809c41a540ef6c4)|P14|
|P14|`python3 waveform.py evidence/reconvergent.vcd --signals out_t out_i --between 14 16`|[e97f4cdf96](https://github.com/juglanshutao-sudo/codex-random/commit/e97f4cdf96dfeffad06975648699c3a14de123bc)|P15|
|P15|`python3 -m http.server 8080 --bind 127.0.0.1`|[0e35a79565](https://github.com/juglanshutao-sudo/codex-random/commit/0e35a795658bfc37a9a2085f24cce1d4d07f3f9a)|P16|
|P16|`python3 -m http.server 8000 --bind 127.0.0.1`|[126710d538](https://github.com/juglanshutao-sudo/codex-random/commit/126710d5385292e98306289a4a3202fb0349520a)|P15|

## 执行、保存与复现

环境为 Debian GNU/Linux 13 x86-64、Python 3.12.14、Node.js 24.22.3、Chromium 156.0.8078.79。浏览器端采用 Playwright 1.62.0；P14 另用 GHDL 5.0.1 和 GTKWave。宿主同时容纳一个主智能体和六个子任务，按槽位释放情况分波派发并复用评审员。冻结版本后的评审只读交付副本。四个界面项目先对截图做独立盲审，再测试交互。主智能体协调登记、参与问题修复并单独整合 Git。

登记前读至共同序号 192，受到并行批次的登记影响更换过候选方向。正式项目连续占用 193–208，登记后替换 0 项。以提交中的代码构建和运行，再核对审查对应的源文件摘要、评审归属与目录索引。16 项审查已闭环，未完成 0 项。[选题与避重](discovery.md) · [整批运行记录](verification.md) · [交互实测](browser-verification.md)

受审代码与证据均包含在批次源码提交 [8cc44a2917](https://github.com/juglanshutao-sudo/codex-random/commit/8cc44a29171d57650349953f49fc7a06eea2412c)，随后以普通合并进入默认分支 [2d5fff6b10](https://github.com/juglanshutao-sudo/codex-random/commit/2d5fff6b10cb76629929dd3a5b0f56d516fb5c3f)。完成登记的事务是 [87604099f7](https://github.com/juglanshutao-sudo/codex-random/commit/87604099f7ea001dd26f9bd37f0aa07e02ab0cf5)。上表链接保留每项各自受审的版本，登记记录保留源码与主分支对应关系。交付文档与运行回执随专属分支和默认分支一并保存。[共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-a9f31e) · [工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-a9f31e) · [全仓分类目录](../../catalog/README.md)

重新验证时检出交付提交，先在仓库根目录运行 `python _lab/batches/20261202-a9f31e/verify.py --final` 和 `python _lab/catalog/build.py --check`，再按项目 README 安装依赖并执行上表命令。需要追踪旧问题时可按“终版源码”列检出受审版本，复用评审中记录的输入。借阅原件的取得、许可及校验值在 P11 README；仓库仅保存可再分发的样本与汇总。

研究证据的范围各有边界。P01 采用等温集中参数模型，P02 为合成载荷，P03 为宽度与运行时长已知的离散调度，P04 的分辨率结果来自同一张照片。P11 是单馆单切分回放，整体绝对命中率低。交互项目实际在 Chromium 上测试桌面及触屏仿真，仓库提供本地运行入口。
