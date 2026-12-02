# 自主研发实验室 · 20261201-3bac1db6

本批登记序号 **642—657**。以下 6 个项目已完成研发与独立评审，其中探索实验 4 项、有实用工作流需求依据 1 项。每项的运行命令均从各自目录执行。页面与索引随仓库提供，浏览器作品通过本地 HTTP 使用。

[共同登记回执](registration.json) · [选题、备选与避重记录](discovery.md) · [根说明书](../../../Codex_自主研发实验室_项目说明书_v3.md) · [全库作品索引](../../catalog/README.md)

## 项目与证据

| 槽位 | 作品 | 类别 | 主要机制 | 实际证据 | 状态 |
|---|---|---|---|---|---|
| P01 | [Arc Design · 短圆弧布点](../../../arc-design--3bac--p01/) | 工程科研 | 固定圆拟合器和 32 次触测，比较三个重复点位与均匀取点的半径精度。 | [9 种条件、4,608 对试验。理想噪声下损失降 35.2%，加入共享点位误差后排序反转。](../../../arc-design--3bac--p01/evidence/design-study.png) | [评审通过](reviews/P01/README.md) |
| P02 | [Splice Lock · 错位后的前缀码](../../../splice-lock--3bac--p02/) | 基础系统 | 保持信源和每个符号码长不变，改树边标签后观察删去一位要多久重新同步。 | [2,048 对删除试验中，观察四位后仍未恢复的次数为 52 和 502。另以精确递推核对有限窗尾概率。](../../../splice-lock--3bac--p02/evidence/survival.png) | [评审通过](reviews/P02/README.md) |
| P03 | [Freefield · 连续内存分配](../../../freefield--3bac--p03/) | 基础系统 | 在同一批对象寿命轨迹上重放首次适配和最佳适配，区分总容量不足与外部碎片。 | [独立逐单元模型核对 491,520 个事件。六组合成参数支持主假设，真实 zlib 分配轨迹上两种策略打平。](../../../freefield--3bac--p03/evidence/panel/strata.csv) | [评审通过](reviews/P03/README.md) |
| P04 | [Paired Queue · 成对排队实验](../../../paired-queue--3bac--p04/) | 工程科研 | 比较两台与三台服务台，测量共用顾客到达和服务抽样对等待差估计方差的影响。 | [5,760 次复现记录。主条件方差比 1.636，95% 区间 1.473—1.805；反例条件下理论方差比为 1。](../../../paired-queue--3bac--p04/evidence/variance-ratio.png) | [评审通过](reviews/P04/README.md) |
| P05 | Corner Census | 基础系统 | Decode oriented corner triples, test piece inventory and twist sum, apply verified face rotations without treating odd permutation as illegal. | — | 作者开发或评审中 |
| P06 | Profile Atlas | 实用软件 | Classify exact shared ICC tag blocks, decode representative typed tags and diagnose structural inconsistencies. | — | 作者开发或评审中 |
| P07 | Bar Loader | 实用软件 | Exact bounded symmetric pairing plus legal outside-in unload/reload transition planning across successive targets. | — | 作者开发或评审中 |
| P08 | Hunk Lamp | 实用软件 | Combine new-side hunk coordinates with coverage counters and distinguish absent instrumentation. | — | 作者开发或评审中 |
| P09 | [Postern Pulse · 邮务中转站](../../../postern-pulse--3bac--p09/) | 游戏 | 玩家同时调度寄出与回收的信件，通过中继台，在指定时刻投递或截获。 | [桌面与模拟触屏走完三个合约并重开存档；同格相遇和反向对穿各有独立规则检查。](../../../postern-pulse--3bac--p09/evidence/desktop.png) | [评审通过](reviews/P09/README.md) |
| P10 | [Cue Quartet · 四人先后](../../../cue-quartet--3bac--p10/) | 创作工具 | 排一段十六拍群舞，以舞者动作触发下一段，改动领舞入拍后可查看全组走位。 | [实际浏览器完成编排、保存重开、打印表和动画导出；500 组舞谱与独立调度模型对照。](../../../cue-quartet--3bac--p10/evidence/desktop.png) | [评审通过](reviews/P10/README.md) |
| P11 | Merge Lexicon | AI 工作流 | Fit a ranked byte-pair model from weighted word sequences with deterministic tie handling and token-offset lineage. | — | 作者开发或评审中 |
| P12 | Fault Choir | 基础系统 | Evaluate single stuck-at faults and fault-free circuit, partition signatures, and synthesize distinguishing input vectors or exhaustively certify equivalence within a stated limit. | — | 作者开发或评审中 |
| P13 | Die Atelier | 游戏 | Persistent physical die-face replacement trades future roll distributions against current order rewards. | — | 作者开发或评审中 |
| P14 | Sheet Ohms | 工程科研 | Derive resistance from current reversal and solve the van der Pauw exponential equation robustly for unequal directional resistances. | — | 作者开发或评审中 |
| P15 | Pixel Opbook | 基础系统 | QOI 64-entry hashed pixel cache, run and modular deltas over RGB(A) with per-op attribution and strict end-marker validation. | — | 作者开发或评审中 |
| P16 | Wind Triangle | 实用软件 | Rotate apparent wind-from vectors by vessel heading, add motion vectors by course and reference frame, preserve calm/unknown direction and cross-check reverse projection. | — | 作者开发或评审中 |

## 本地体验

### P01 · Arc Design · 短圆弧布点

进入[项目目录](../../../arc-design--3bac--p01/)，执行 `python -B arc_design.py sample --span 60 --scenario site --trial 7`。细节见[运行说明](../../../arc-design--3bac--p01/README.md)、[参照与依据](../../../arc-design--3bac--p01/REFERENCES.md)和[评审记录](reviews/P01/README.md)。

### P02 · Splice Lock · 错位后的前缀码

进入[项目目录](../../../splice-lock--3bac--p02/)，执行 `python3 -B splice.py trace examples/channel.json examples/deletion.json`。细节见[运行说明](../../../splice-lock--3bac--p02/README.md)、[参照与依据](../../../splice-lock--3bac--p02/REFERENCES.md)和[评审记录](reviews/P02/README.md)。

### P03 · Freefield · 连续内存分配

进入[项目目录](../../../freefield--3bac--p03/)，执行 `python3 freefield.py replay examples/preserve-large.csv --capacity 11`。细节见[运行说明](../../../freefield--3bac--p03/README.md)、[参照与依据](../../../freefield--3bac--p03/PROTOCOL.md)和[评审记录](reviews/P03/README.md)。

### P04 · Paired Queue · 成对排队实验

进入[项目目录](../../../paired-queue--3bac--p04/)，执行 `python paired_queue.py run examples/quick.json quick-run`。细节见[运行说明](../../../paired-queue--3bac--p04/README.md)、[参照与依据](../../../paired-queue--3bac--p04/REFERENCES.md)和[评审记录](reviews/P04/README.md)。

### P09 · Postern Pulse · 邮务中转站

进入[项目目录](../../../postern-pulse--3bac--p09/)，执行 `python3 -m http.server 8761 --bind 127.0.0.1`。细节见[运行说明](../../../postern-pulse--3bac--p09/README.md)、[参照与依据](../../../postern-pulse--3bac--p09/DESIGN.md)和[评审记录](reviews/P09/README.md)。

### P10 · Cue Quartet · 四人先后

进入[项目目录](../../../cue-quartet--3bac--p10/)，执行 `python3 -m http.server 8760 --bind 127.0.0.1`。细节见[运行说明](../../../cue-quartet--3bac--p10/README.md)、[参照与依据](../../../cue-quartet--3bac--p10/docs/design.md)和[评审记录](reviews/P10/README.md)。

## 执行与复验

项目代码、样本及本地运行方式由 16 个登记槽位独立维护。主智能体负责共享登记、快照、证据汇总及非强制推送。Linux x86-64，主要环境为 CPython 3.12、Node 和 Chromium；各项目在 README 标明所需版本及外部依赖。触屏验证使用 Chromium 模拟设备。研究结果基于各自声明的数据、仿真或软件运行，无用户访谈或硬件测试的项目未将其列为证据。

本批使用宿主提供的独立上下文，每次最多 1 位主协调者和 6 位工作者。研究项目每项由不同于作者的三名评审检查问题与文献、方法与实现、独立复现与反例。科研负责人在运行主实验前将协议摘要与哈希发送给协调者；项目 Git 历史中首次协议提交同时包含结果。各评审在固定版本上独立检查结论与结果。评审目录保留报告、复验版本和未纳入结论的边界。独立角色标识、需求依据、运行示例与被审代码提交也可在项目的 `project.json` 查看。

不同用户启动的并发团队均使用同一登记分支。批次分支为 `lab/20261201-3bac1db6`，规范交付分支为 `main`。恢复时按原登记号和已保存项目继续，详见[登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/4aecfe59c543a1f8db18a2ea8ba8d81a11857438)。
