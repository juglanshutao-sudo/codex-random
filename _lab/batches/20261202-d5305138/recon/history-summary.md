# 历史与同期机制去重速览

## 审计范围与快照

- 仓库：`/workspace/scratch/d530513807aa/codex-random`。
- 历史快照：`a911e9d637591a76be1cbd935f192a878d4282a7`。
- 已读取：根 `README.md`；`_lab/catalog/README.md` 的组织方式；`_lab/catalog/projects.json` 全部元数据；`_lab/catalog/build.py`；索引机制为空的 16 份 `project.json` 及相应 README 首段；少数近邻 README；两份批次展示入口及一个展示生成器。没有遍历历史项目源码。
- 根目录没有 `AGENTS.md`；`_lab/` 下没有发现 AGENTS。
- 历史索引 496 条：A31、B47、C110、D45、E24、F105、G65、历史65、自定义类别4。
- 所有 496 条 `source_sha256` 均与当前源文件相符，未缺源文件；`python _lab/catalog/build.py --check` 在上述快照退出 0。
- 同期登记来源：主智能体导出的 `/workspace/scratch/d530513807aa/recon/registry-summary.txt`，1092 行、1091 个唯一目录（`yarn-grade--c792--p05` 两条）。这份摘录没有登记状态与完整上下文；以下“已有/已占用”意指已有匹配的登记摘要，最终仍按共同登记事务处理。

## 规范入口与展示约定

| 用途 | 路径 | 观察到的约定 |
| --- | --- | --- |
| 启动及规则 | `README.md`、`Codex_自主研发实验室_项目说明书_v3.md` | 根 README 保留历史手工简介及自动索引、批次报告链接；规则 §4、§12.3、§13要求按机制去重、从规范元数据生成索引、展示真实状态。 |
| 全局可搜索事实索引 | `_lab/catalog/projects.json` | 每项含 title、summary、category、status、path、source、source_sha256，按存在情况带 project_id、version、batch_id、run、demo、review。 |
| 全局展示 | `_lab/catalog/README.md` | 按 A–G 分组，保留历史类别及其它类别，项目简介后附体验/审查链接。 |
| 全局生成器 | `_lab/catalog/build.py` | 读取根层项目，以及 `projects/*/project.json`；历史项目用 README 前段；支持 `--check`。不要让各负责人同时重写全局派生文件。 |
| 批次详细展示示例 | `_lab/batches/20261201-f33702/gallery.md` | 槽位、真实状态、机制、项目树摘要、运行/演示/验证/审查/迭代/元数据链接，顶部列验收与配额。 |
| 批次展示生成示例 | `_lab/batches/20261201-f33702/build_gallery.py` | 从指定 Git 提交读取已保存数据，核对 P01–P16 和唯一目录，按实际元数据验收标记计数。 |
| 批次 HTML 展示示例 | `_lab/batches/20261201-fen-781d/index.html` | 可参考其独立批次展示形式；没有发现统一的全局 HTML 展示替代 catalog README。 |
| 批次报告示例 | `_lab/batches/20261201-fe49a5ab/report.md` | 根 README 当前直接链接的批次报告之一。 |

新元数据建议直接使用 `category: A…G`、`project_id`、`batch_id`、`slot`、`path`、`title`、`purpose`、`user_action`、`core_mechanism`、`status`、`version`、`run`、`demo`、`review`，并另存研究/需求配额与对应证据。全局生成器不读取 `mechanism` 或 `description` 作为 summary；有一整批只写这两个字段，导致其 16 项在索引中机制为空。也不把 `entrypoint` 自动作为 run。新批次应避免这个兼容性坑，毋须修改旧项目。

## 密集机制：C 实用软件

目前 C 类高度集中在“格式语义解析 → 校验/对账 → 保守变换 → 逐行/逐字节来源证据”的独立 CLI，继续只换格式风险很大。

- **日历、时间及字幕**：`calendar-fold` 时区映射；`ical-exception-desk` 日历例外；`invite-ledger` 邀请修订；`interval-choir` 可用区间交集；`cue-measure` 字幕换行；`cuepair` 单调多对多字幕对齐；`cue-loom` 分段仿射重定时；`clock-splice` WebVTT/MPEGTS 环绕。登记另有 `caption-splice`、`calendar-remap`。
- **音视频文件及乐谱**：`pedal-ledger` MIDI 踏板/时钟；`tempo-inverse` MIDI 双向定位；`bwf-slice`/`splicemark-bwf` 录音切片对齐；`runfold` RIFF cue；`aiff-loopledger` AIFF 循环；`frame-reliquary` APNG；`range-reel` HLS 字节范围；`tie-ledger` MusicXML 连音；`choir-rehearsal` 分谱转 MIDI。
- **文献、书籍与档案**：`citation-hop` Pandoc/CSL；`bib-portage` AUX/BibTeX 依赖子库；`folio-map` PDF PageLabels；`page-crosswalk` EPUB 印刷页码；`note-return` 脚注往返；`variant-folio` TEI 校勘；`folio-rescue` OCFL/BagIt；`marc-folio` ISO2709；`folio-sort` MARCXML；`canvas-folio` IIIF。
- **翻译/字体**：`catalog-mender`、`po-release-delta`、`plural-bridge`、`plural-witness`、`tm-concord`；`axis-cabinet` 可变字体轴；`glyph-ration` 位图缺字/裁切；登记更多字体核验。
- **测量/科研格式与地理**：`cf-lens`、`cf-seams`、`hduatlas`、`parquet-sieve`、`segy-tracebook`、`bottle-flags`、`star-section-ledger`、`pass-splice`；`exif-frames`、`raster-footfall`、`seam-atlas`、`nmea-fixbook`、`trail-stations`、`relation-rings`。
- **成绩、配对及财务对账**：`swiss-pair` 瑞士配对；`score-tie` 同分规则；`control-splits`/`punch-desk` 定向成绩；`settle-sheet` 加权分账退款；`split-journal` 拆分对账；`batch-balance` 全局强制/歧义对账；`qso-stitch`/`reciprocal-log` 双向通联日志。
- **数量/库存计算近邻**：`brickbill` 多文件模型 BOM；`ladder-fit` 电阻库存配比；登记 `kit-shortfall--7ef6--p08` 用最大流分配替代物料、`sine-stack--68f0cdf3--p16` 量块库存组合。这些不是器材借还或多日工作人员排班应用。

## 密集机制：D 创作工具

- **音序/演奏/合成**：`phase-score` 欧几里得节奏；`clickmap` 精确拍带；`fretwalk` 指法最优路径；`pleat-score` 异音琴气量/指距；`reed-map` SFZ；`table-reed` 谐波波表；`grain-almanac` 颗粒合成；`comb-score` Karplus–Strong；`endless-stair-score` Shepard–Risset；`tower-method` 换钟；`wavecue` 循环边界。
- **纹样、布艺、排线**：`edge-quilt` Wang 图块约束；`patch-parlor` 纹理缝合；`running-thread` 跑针；`stitch-graph` 连针路由；`yarn-grade` 段染纱；历史 `inverse-weave-lab`/`selvedge-loom`/`shuttle-atlas` 四综织谱反推。登记 `loopledger` 针床线圈生命周期。
- **制造与纸物**：`bridgecut-studio` 镂空桥接；`kerf-folio` 刀缝校准；`segment-ring` 木碗分段；`taper-atelier` 锥台展开；`vernier-paperworks` 游标纸模；历史 `foldroom` 八页小书、`spindle-atlas` 诡盘、`whale-lift` 凸轮纸鲸。登记 `crease-census` 单顶点折痕判定、`flexagon-atelier` 三面六角屈折纸、`sliceform-theatre` 正交截片插接。
- **图形/光学/影像**：`shadow-foundry` 三投影视觉外壳；`filter-folio` 双图滤镜编码；`lenticular-proof` 柱镜栅距；`stereofold` 自动立体图；`sprite-quilt` 裁边去重装箱；`svg-viewport-lens` 嵌套视口；`nib-foundry` 宽尖扫掠轮廓；`typecase-proof` 字偶。
- **动画近邻**：历史 `shadowplay-studio/README.md` 明确通过站位和俯仰/扬臂/屈肘面板编辑关键帧，直接更新关节变换矩阵，导出 GIF。登记 `exposure-ledger--deda--p15` 是分层摄影表映射保持格/换画/空格到离散帧；`projects/umbrella-type--88bb--p15` 是六杆伞骨字母显隐；均未在摘要中登记逆运动学/末端约束求解。
- **笔绘路径近邻**：登记 `projects/plot-route--8c7d55fa--p08` 已做方向锁定、笔层约束下的笔画次序/端点方向优化，勿重新包装成普通 plotter 路径优化器。

## 密集机制：F 科研

F 已有105项，加自定义类别3项、登记中更多：多数是合成真值下两个或数个方法的配对实验。单纯“实现经典算法，再与朴素方法比较”容易只换对象。

- **数值误差/求根/积分**：`sumledger` 求和；`horner-witness` 补偿 Horner；`node-verdict` 插值节点；`monotone-bench` 插值过冲；`root-census` Sturm；`periapsis-bench` Kepler 求根；`pendulum-clock` 等力预算积分；`step-pair` 交替 Verlet 稳定性；`crossing-drift`/`impact-almanac`/`switch-hour` 事件定位。
- **热/力/光/声**：`cellar-heat`、`stefan-front`、`resistance-ledger`、`radiant-rest`、`fog-mixer`；`spoke-fork` 张力刚度识别；`catenary-bias` 悬链近似；`fringe-wash` 薄膜；`array-bearings` 阵列测向；`foldback-bench` 重采样；`phase-ballot` 谱峰；`pitch-ledger` 基频；`quiet-lattice` 量化抖动。
- **统计/缺测/校准**：`ratio-compass` Fieller；`competing-clocks`/`lantern-survival` 生存；`calibration-terraces`/`calibridge` 保序；`gap-allan`/`gap-thermograph` 缺测；`rounded-bootstrap-coverage` 量化置信区间；`median-furnace` 污染中位数；`raking-bench` 部分识别；`strata-draw` 分层抽样。
- **队列/库存/排程**：`lotline` 公共队与分队；`queue-glass` FCFS/SJF；`backfill-lane` 回填；`congestion-calendar` 资源排程；`expiry-ledger` 易腐库存；`storage-foresight` 水库；`lead-tail` 安全库存；`intermittent-desk` 断续需求。登记另有 `lift-calendar` 电梯、`freight-lots` 固定启运库存调拨。

## 密集机制：G 基础系统

- **持久化/事务/编辑**：`journal-kiln` 提交帧/WAL恢复；`page-vault` COW B+树双根槽；`version-weir` 快照隔离；`replica-folio` 字符 CRDT；`splice-folio` 持久 piece table；登记 `flash-ledger` 闪存断电、`commit-window` 组提交。
- **语言/推断/虚拟机**：`lineage-type` HM let 多态；`unit-forge` 量纲和温差类型；`stack-seal` 栈效应合一；`jump-foundry` 汇编跳距松弛；`reverse-leaf`/`unspool-vm`/`chalkback` 可逆栈机；`binder-trace` de Bruijn 捕获规避；`peg-witness` PEG 差分；`cell-reckoner`/`branch-sheet` 增量电子表格。
- **自动机/证明/约束**：`finiteglass` 最小化和最短区分字；`state-lens` Mealy 等价；`synchrony-word` 复位词；`transducer-desk` FST；`token-reach` Petri；`trace-alignment` 工作流；`clause-court` SAT极小核；`congruence-kiln` 同余闭包；`ideal-witness` Gröbner；`version-cairn` 版本约束。
- **压缩/索引/草图**：`bwt-shelf` FM索引；`quantile-weft` wavelet matrix；`prefix-pottery`/`alphabetic-press` 限长/有序前缀；`delta-rill`/`gauge-pack` 变长编码；`tilepatch` 瓦片预测；`bloom-orchard`/`collision-counter`/`sketch-census`/`theta-ledger`；`rendezvous-rings` 一致性哈希。
- **并发近邻**：`rate-rehearsal` 同步数据流周期平衡及阻塞；登记 `rendeztrace--13021313--p12` 零缓冲同步通道交错和死锁见证，`causal-postmarks--b19e--p14` 向量时钟，`projects/packet-fair--7cd83307--p01` DRR 类包轮询公平。
- **不要误判为空白**：登记 `freefield--3bac--p03` 已比较 first-fit/best-fit，同样拆分与立即合并；`weak-key-heap--a91b87--p14` 已实现 ephemeron 键可达不动点。普通分配器和普通 GC 图示不应作为“未占用”推荐。

## 优先可立项方向（由摘要检索推断，尚非登记承诺）

这六项在1092条登记摘要及496项历史元数据中未发现同用途且同核心机制的直接命中。使用者工作流、完整体验和难点要保留，不能退化为输入文件后输出校验报告。真实需求证据、三个参照和最终共享登记由立项负责人继续完成。

| 候选 | 可区分的核心机制与完整体验 | 最近邻及边界 |
| --- | --- | --- |
| C 器材借还与预约台 | 序列号器材/套件；预约区间包含周转时间；借出、部分归还、损坏隔离、候补提升；SQLite 持久化；冲突可解释且人工调整可撤销。 | `museum-of-loans` 是策展游戏；`kit-shortfall` 是单次物料替代最大流。新的重点是跨时间的真实资产生命周期。 |
| C 技能约束的多日排班与换班修复 | 可用时段、岗位资格、连续班限制、工作量公平；锁定已发布班次；人员缺勤后最小改动修复；解释不可行的具体约束；保存版本与换班历史。 | `roster-rank`/`seat-forge` 是一次匹配研究，`congestion-calendar` 是工作任务资源排程。新项目是多日人员排班的完整应用。 |
| D 约束式二维骨骼/纸偶动画台 | 拖动手脚末端；FABRIK或CCD类逆运动学；关节角限、脚锁定、多目标权重；关键帧曲线与插值；可重开场景、SVG/GIF或帧导出。 | `shadowplay-studio` 为手动站位及关节角编辑，未见末端反求/约束求解；`exposure-ledger` 只是曝光表。要明确多目标不可达反馈。 |
| D V-fold/平行折立体卡设计台 | 两书页开合几何、折件附着与闭合约束；三维折起预览；越界/碰撞标记；实际可装配的裁切、山谷折线和粘贴模板。 | `crease-census` 是单顶点平折条件；`sliceform-theatre` 是正交插片；`flexagon` 是纸带翻面。不能只画一张装饰纸模。 |
| G 有损乱序链路的可靠字节传输 | Selective Repeat ARQ；有限序号空间、ACK/重传、窗口约束、重复包抑制与有序重组；确定故障重放；端到端摘要；可运行本地UDP双端或严格模拟器。 | `packet-fair` 是队列公平；`postern-pulse` 是包移动游戏；没有检出 ARQ/滑窗重传 claim。保留序号回绕与陈旧ACK的困难案例。 |
| G 控制流上的借用与资源生命周期检查器 | 小语言中的move/shared/mutable borrow；CFG 活跃范围；分支和循环流分析；生命周期结束/释放顺序；错误带可重放路径与最小实例。 | `lineage-type` 是 HM 类型，`stack-seal` 是栈效应；没有检出借用/所有权分析 claim。不要仅做语法级“变量已用过”检查。 |

优先组合：C 借还 + C 排班能改变本仓库实用软件几乎都为格式CLI的分布；D IK 比新音乐合成/纸面纹样更稀疏；G ARQ 与借用检查器均有足够技术深度和清楚的验证对象。D 立体卡的几何和物理可装配验证成本最高，可作为备选。

## 搜索与交接

直接在两份事实源检索，不再分发完整历史：

```sh
rg -ni '关键词|同义机制|英文术语' /workspace/scratch/d530513807aa/recon/registry-summary.txt
rg -ni '关键词|同义机制|英文术语' /workspace/scratch/d530513807aa/codex-random/_lab/catalog/projects.json
```

若出现近邻，再读取对应 README；若实际机制仍可能重复，才打开其实现。历史摘要不证明已经完成或通过审查，登记摘录也不证明该登记仍处活动状态。新项目最终归属仍由当前共同登记确认。

本速览未修改仓库、未提交、未写共享分支。唯一写入是此研究中间文件。
