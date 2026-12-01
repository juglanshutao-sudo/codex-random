# fe49a5ab 批次交付门核对

2026-12-01 UTC，/root/p04 只读核对。工作树代码基点 fd810e57bd5e850208832d876e20e343bfe50401；核对时发布元数据仍在整合。逐槽读了候选项、项目元数据、说明与证据路径，并检查批次审查原件。以下为对既有证据的再审；没有声称重新运行全部产品。审计者是 P04 作者，P04 的独立验收取自 P10、P12、P13 原件。表中末列路径相对于各自项目根；项目目录名统一为“所列 slug + --fe49a5ab--pNN”。

| 槽位 / slug | 计数及价值的外部依据 | 实际成果与适用边界 | 证据路径 |
|---|---|---|---|
| 01 sumledger | 探索；CPython fsum、NumPy 成对累加、Julia 补偿求和实现 | 对精确二进有理数的 2700 行比较，H1/H3 支持，H2 被反驳；未覆盖上溢、下溢或硬件舍入模式 | docs/references.md、docs/protocol.md、evidence/summary.json、evidence/nested-orders.csv |
| 02 calibridge | 探索；scikit-learn 校准文档和校准/漂移论文 | 41 档合成二元概率，PAV 对恒等的效果随真值、漂移和标签数改变；仅适用实测生成条件，另有独立种子确认 | docs/design.md、docs/sources.md、evidence/main/trials.csv、evidence/confirmation.txt |
| 03 fillfront | 探索；Davis 调查、最小度/稀疏排序论文与 SuiteSparse AMD 接口 | 102 个带标号图实例、414 个排序记录，以及 V4 数值消去交叉检验；内置图族、小型精确搜索和所用数值例，不等于大型矩阵实测 | README.md、evidence/study.tsv、evidence/numeric-family.csv |
| 04 tickcarry | 探索；FFmpeg 保留包状态、TTML2 有理帧率、CMTime 时基 | 336 条比较，独立/连续时间约定产生不同正确输出，V3 增加半样本源入点；理想数字时间，未测设备漂移和听感 | docs/design.md、evidence/study.csv、evidence/trim.csv |
| 05 cuepair | 需求；Subtitle Edit 合并两字幕预览和 Helsinki-NLP 的分合对齐流程 | 真实 NASA 两组字幕和自制门廊例，同步线索可复核，时间重合不能证明翻译匹配；NASA 文本未再分发 | EVIDENCE.md、examples/porch-transcript.txt |
| 06 servicefold | 需求；Google Transit 明列站点与形状次序错误；GTFS 规范和 PostGIS 线定位为参照 | HSL 正式数据对照、回折反例与每站输出。紧凑局部投影，路线起点 150 km 以内、均纬 ±85°，不是完整 GTFS 或实时定位 | README.md、examples/hsl/ATTRIBUTION.md、evidence/hsl.json |
| 07 hduatlas | 需求；STScI Kepler 工作流用 notebook 打开 APERTURE；Astropy/CFITSIO 说明像素窗口 | 原始 77,760 字节 Kepler FITS 及与 CFITSIO 对照。未压缩二维图像和本地像素；表列、WCS、解压缩超出范围 | docs/sources.md、evidence/kepler-hdus.json、evidence/aperture.csv、evidence/v3-stamp.txt |
| 08 brickbill | 需求；LDraw 论坛记录 1400 多件模型作者索要完整用件表与作者回复，LDView 有实机型分色清单 | OMR 火箭橇和 3037 件歼星舰核账，颜色/实体单位以给定目录为准，不能核实商店库存。CC BY 2.0 模型带署名 | docs/sources.md、evidence/rocket.csv、evidence/star-check.txt |
| 09 tidal-council | 游戏；Into the Breach、Mini Metro、Wingspan 开发方描述提供体验参照 | 8 潮经营、种子重玩、浏览器桌面与窄屏实操；是游戏约束，不是候鸟生态模拟验证 | docs/design.md、docs/visual-check.md、evidence/browser.txt、evidence/terminal.png |
| 10 strata-press | 艺术；NPS 峡谷成层材料、D3 area、SVG2 painting 提供时序与表现参照 | 事件次序、可重开、阶段导出、移动交互与实际截图；虚构剖面，不做地质测量 | docs/design.md、docs/iterations.md、evidence/browser-v3.txt、evidence/drape-v3.txt |
| 11 fretwalk | 创作工具；MuseScore 手册记录保音高换弦流程，指法论文和 W3C tablature 参照。未额外计需求 | 公版旋律八小节，Verovio 实际重开 MusicXML，固定指板约束下全局最优；成本不验证真实手感，单声部 | README.md、evidence/frere-jacques.musicxml、evidence/editor-import.txt |
| 12 replygrove | 需求；Debian 邮件线程索引、IETF 导出、Apache 真 mbox 显示跨月缺父件 | 实际跑 2019-01 httpd-dev 月档，保留聚合结果，仓库内演示为虚构；缺失仅相对当前输入，非完整 IMAP THREAD | docs/design.md、evidence/public-archive.md、evidence/ancestry.txt |
| 13 relevance-desk | 需求；ASReview Screening/Simulate 记录筛选、改判和排序；Kitchenham/FASTREAD 有真实人工标签 | 本地可重开及回放，独立重跑 1698 行留出配对；真实基准只有一个筛选主题，举例文章事后选取，不支持普遍效果 | README.md、docs/design.md、benchmark/SOURCES.md、evidence/heldout.csv |
| 14 wavecue | 创作工具；Audacity 双声道零交叉残响/点击和 SFZ 循环末位偏移是具体编辑问题，未额外计需求 | 真实 GPLv2 长笛采样，8 周期 33176 帧，FFmpeg 解码及独立逐样本复核。原评审没做主观听评；须按最终实际播放路径披露 | docs/design.md、examples/provenance.md、evidence/audition.wav、evidence/iterations.md |
| 15 lantern-parity | 游戏；Flip、Jaap's Puzzle Page 和仓库《缺行谱》规则、示例与验证材料 | GF(2) 可达、最短提示与排练，全局穷举仅用于声明的小盘及已测中盘；移动验证为 Chromium 触摸模拟器 | docs/design.md、docs/verification.md、evidence/v3-browser.txt、evidence/rehearsal.png |
| 16 finiteglass | 基础系统；automata-lib、JFLAP 最小化工作流、dk.brics 最短词 API、RFC 8259 数字语法；用户痛点从工作流推断，未额外计需求 | 有限确定机全语言区分，标准语法案例和独立深链基线；不能证明真实解析器全规范合规，笛卡尔积受内存限制 | docs/references.md、evidence/difference.json、evidence/chain-timing.csv |

**配额与独立性。** 16 个作品全部有 project.json、README、V0 至 V3 实质记录或散列，检查时 16 个 verified 与复验文件已齐；项目源码对各自受检提交没有新的程序改动。P01–P04 正好 4 项探索，各有文献、方法、复现三项原件及相应修正复查。明确登记并有真实工作流的 P05、P06、P07、P08、P12、P13 共 6 项需求。P11/P14 有额外的工作流证据，未膨胀配额。P09/P10/P15 三个浏览器作品均有盲审、最终桌面/窄屏材料与终检。题材覆盖 A–G；CLI、算法或研究形式集中，占 13/16。没有访谈、用户量或商用成效的批量实证。P05/P06/P14 的 V2、V3 可能指向同一个公开提交，项目迭代材料记录了两种实质作用，不要表述为两个独立 Git 提交。候选与证据源见 _lab/batches/20261201-fe49a5ab/{candidates.json,launch.md,versions.json,reviews/}。

**发布交付需单独核对。** 此检查仅从工作树证明研发达标 16、探索 4、需求 6。最后报告每槽应有类别、玩法/用途、成品/证据/代码及审查链接、状态；给出首选体验与理由、批次号、执行环境、并发 7 含主控、登记提交 f6653af、最终保存与复验版本、未完成项/恢复动作。P04 用四种分配策略及两套时钟，总览说明应写准确。实际研究标签需分别写明 P01 仅部分支持、P02 主假设的生成条件、P03 所测图族、P04 理想时钟条件。曾在初审发现的问题均有归属/复验，最终仍应披露实际平台、数据、感知范围及 P14 音频播放条件。

工作树发布整合同时在进行。先前 _lab/catalog/projects.json 共 85 条且本批 0 条，需以最新 checkout 跑 _lab/catalog/build.py --check（若该版本支持）/等价差异检查，确认纳入 16 槽、保留别批、根 README 有统一入口，展示可到运行、图示/演示和审查。提交后按说明书 §12.4 对远端默认分支及这 16 个目录、索引、报告做内容回读，另核对协调分支状态；还没有这一步时区分研发达标、工作分支保存与默认分支交付。此审计不代替远端取证。
