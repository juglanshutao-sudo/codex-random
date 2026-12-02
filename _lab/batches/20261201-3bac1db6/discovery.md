# Batch discovery · 20261201-3bac1db6

The historical scan used all 63 project README blobs on main at `36bfbe02b95d71303c9b3cf0722eaac99f820d70`. The root page linked 27. No root AGENTS.md was present. Existing project instructions are scoped inside their respective projects. The batch has its own sparse development checkout and branch. Original working tree and index were clean after checkout. The source brief is root Markdown blob `b0985ad650e3dceb96f5523b872de2f1d4c533e8`. Read sections 0–15, consulted the appendix C templates, and used the native Designer branch at `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3` for authored interfaces.

Host: Linux x86-64, Python 3.12.14, Node, GCC, Go, FFmpeg, Chromium and Playwright available. A separate managed network permission enabled Git. Available concurrency: one coordinator and at most six worker slots. Owners and independent reviewers receive separate task contexts. The root serializes Git operations. No hardware rig was used.

## Accepted proposals

### P01 · Arc Design (F)

Metrology researchers choose where to acquire a fixed number of points on a known partial aperture. Design acquisition locations and compare radius information under one fixed estimator. Replicate at endpoints and midpoint versus uniform angle coverage under the same circular arc, sample budget and estimator; investigate systematic placement or measurement deviations.

- Inputs and deliverables: Angle design, aperture, seed and noise model to paired errors and stratified design comparison.
- Differentiation: Earlier d87c50/P03 compares estimators on the same data. This compares physical acquisition designs with one fixed estimator.
- Challenges: Information versus systematic errors / equal measurement budget and error pairing
- Uncertainty: When does concentrating observations reduce radius uncertainty, and when do repeatable site errors defeat that gain?
- Validation: Compare analytic linearized design predictions, seeded observations and explicit failure regimes. Conditions: local CPU and the inputs and runtime specified by the project.

### P02 · Splice Lock (G)

Communication researchers inspect how variable-length codes regain true symbol boundaries after a single dropped bit. Compare resynchronization tails across codebooks of identical symbol lengths but different edge labels. Track true and corrupted decoder boundaries, detect first aligned boundary and right-censor unresolved tails; isolate tree labeling at unchanged expected cost.

- Inputs and deliverables: Prefix code, symbol distribution, bit deletion and streams to boundary lag distributions and witness traces.
- Differentiation: Earlier alphabetic code optimizers including f33702/P03 minimize length or balanced splits. This holds lengths fixed and measures post-deletion lock recovery.
- Challenges: Defining true boundary after deletion / comparable streams and censored recovery
- Uncertainty: Can relabeling a fixed tree change recovery tails at identical coding rate?
- Validation: Enumerate finite small messages plus reproducible sampled long streams with a second decoder oracle. Conditions: local CPU and the inputs and runtime specified by the project.

### P03 · Freefield (G)

Allocator researchers replay allocation lifetimes under finite contiguous memory. Replay identical traces under competing placement rules. Compare first and best fit with identical splitting, immediate coalescing and failure semantics.

- Inputs and deliverables: Seed and request lifetimes to placement ledger, fragmentation and failure metrics.
- Differentiation: Unlike cache admission or external sorting, studies contiguous holes and placement.
- Challenges: Comparable deallocation after failures / distinguishing capacity and fragmentation
- Uncertainty: Does best fit lower fragmentation failures across mixed lifetimes?
- Validation: Replay adversarial and seeded workloads against a cell oracle. Conditions: local CPU and the inputs and runtime specified by the project.

### P04 · Paired Queue (F)

Simulation practitioners measure uncertainty of differences between staffing policies. Estimate a queue-policy difference with coupled versus independent randomness. Compare common per-customer variates against independent streams across independent replications of a finite queue.

- Inputs and deliverables: Arrival/service settings and seeds to raw queue costs, variance ratios and intervals.
- Differentiation: Different from systematic sampling or change detection, manipulates coupling across queue policies.
- Challenges: Fair use of draws / variance inference across independent pairs
- Uncertainty: When does coupling help or fail under changed staffing?
- Validation: Exact small queues and multi-condition paired difference variance. Conditions: local CPU and the inputs and runtime specified by the project.

### P05 · Corner Census (G)

Cube puzzle designers need an explanation when an entered pocket cube cannot be reached by turns. Import 24 facelets, identify corner pieces and verify reachability, apply or reverse a turn sequence. Decode oriented corner triples, test piece inventory and twist sum, apply verified face rotations without treating odd permutation as illegal.

- Inputs and deliverables: Facelets or move sequence to decoded pieces, invalidity witness and verified reconstructed facelets.
- Differentiation: Unlike rolling stamp-cube games this models a fixed-centre convention for twistable corner cubies.
- Challenges: Corner orientation conventions / distinguishing odd permutation from single twist
- Uncertainty: Can independent facelet rotation agree with cubie transitions?
- Validation: Known legal moves, deliberately twisted corner, random inverse roundtrips. Conditions: local CPU and the inputs and runtime specified by the project.

### P06 · Profile Atlas (C)

Color technicians inspect ICC profiles that share or misaddress tag payloads. Map tag records to byte ranges and find aliases, overlaps and out-of-bounds records. Classify exact shared ICC tag blocks, decode representative typed tags and diagnose structural inconsistencies.

- Inputs and deliverables: ICC bytes to auditable tag table with payload ranges, values and diagnostics.
- Differentiation: Compared with Lab color measurement (#135) this investigates profile storage relationships and types.
- Challenges: Legal aliasing versus overlap / endian type parsing
- Uncertainty: Can common OS profiles and synthetic broken tags be diagnosed precisely?
- Validation: Independent LittleCMS profile, aliased fixtures and corrupted offsets. Conditions: local CPU and the inputs and runtime specified by the project.

### P07 · Bar Loader (C)

Club weightlifting meet loaders check how to reach successive requested weights with finite plate pairs. Enter bar, collars, inventory and a series of attempts, get the two sleeve stacks and inside-out change instructions. Exact bounded symmetric pairing plus legal outside-in unload/reload transition planning across successive targets.

- Inputs and deliverables: Bar specifications, plate pairs and target list to stacks, plate moves, infeasibility and inventory ledger.
- Differentiation: Prior balance scale puzzles infer an odd weight; this plans symmetric physical plate stacks and between-attempt changes.
- Challenges: Finite inventory / preserving inner sleeve prefix during changes
- Uncertainty: Can equal-weight stacks be chosen to reduce subsequent handling?
- Validation: Compare small inventories to exhaustive solutions, replay every load action and recompute weights. Conditions: local CPU and the inputs and runtime specified by the project.

### P08 · Hunk Lamp (C)

Maintainers inspect which changed executable lines their coverage run exercised. Join a unified diff to LCOV and examine per-hunk gaps. Combine new-side hunk coordinates with coverage counters and distinguish absent instrumentation.

- Inputs and deliverables: Unified diff and LCOV to annotated changed lines and machine-readable result.
- Differentiation: Unlike cue or timeline editing, correlates code coverage with the changed side of patches.
- Challenges: Unusual diff line ranges / absent versus zero counters
- Uncertainty: Can path and hunk alignment stay exact across deletions and renames?
- Validation: Compare fixture changes to hand-labeled covered and unmeasured coordinates. Conditions: local CPU and the inputs and runtime specified by the project.

### P09 · Postern Pulse (B)

Players program dispatches across a tiny two-sided sorting floor to deliver letters through one another’s lanes. Choose launch lane and relay gate setting each turn; watch both sets of envelopes advance simultaneously. Finite-turn simultaneous packet movement with collision cancellation, directed relay plates and timed delivery scoring, against replayable adversaries.

- Inputs and deliverables: Seed or authored puzzle and move choices to tick-by-tick board, score and replayable campaign.
- Differentiation: Different from routing static rail cars or signal network scheduling; transient opposing tokens annihilate in simultaneous cells and edge-crossings.
- Challenges: Simultaneous edge swaps / tactical depth with discoverable timing
- Uncertainty: Can players counter a visible incoming sequence and replay decisions?
- Validation: Hand-solved campaign levels, explicit collision traces, browser play and save/reload. Conditions: local CPU and the inputs and runtime specified by the project.

### P10 · Cue Quartet (D)

Dance makers compose a quartet in which movements start from another dancer's cue. Edit performer movement phrases and cue dependencies, replay a spatial score and export it. Resolve performers' start dependencies and offsets to timelines, expose timing cycles and simultaneous spatial situations.

- Inputs and deliverables: Authored phrases, positions and dependencies to saved choreography, notation and staged playback.
- Differentiation: Different from hocket beat interleaving (#153), one dancer's cue changes dependent phrase timing and position.
- Challenges: Cycle diagnosis / explaining synchronized movement on small screens
- Uncertainty: Do dancers keep consistent cues after editing a precedent?
- Validation: Author dependencies, reject loop, reopen score and inspect performance. Conditions: local CPU and the inputs and runtime specified by the project.

### P11 · Merge Lexicon (E)

Language technology learners train and audit a small byte-pair tokenizer on their own corpus. Learn ranked merges, inspect learned pair counts, encode text and roundtrip unseen UTF-8. Fit a ranked byte-pair model from weighted word sequences with deterministic tie handling and token-offset lineage.

- Inputs and deliverables: Corpus and held-out documents to persisted trained model, explanations and held-out token costs.
- Differentiation: Unlike hyphen classification (#191) or OCR fusion this learns reversible byte segmentations.
- Challenges: Overlapping pair counts / unseen bytes and boundary policy
- Uncertainty: Can one explain each merged token on held-out multilingual data?
- Validation: Train/test split, save reload, roundtrip all bytes; compare a known example. Conditions: local CPU and the inputs and runtime specified by the project.

### P12 · Fault Choir (G)

Logic teaching labs need to know which single stuck-at line faults are distinguishable with a set of input vectors. Supply a small acyclic combinational circuit and test vector set, group faults by observable signature and propose separating vectors. Evaluate single stuck-at faults and fault-free circuit, partition signatures, and synthesize distinguishing input vectors or exhaustively certify equivalence within a stated limit.

- Inputs and deliverables: Netlist, outputs, input patterns to detection matrix, unresolved fault classes, witnesses and reusable test batch.
- Differentiation: Unlike propagation-delay timing and sequential control, studies functional indistinguishability of manufacturing faults across input vectors.
- Challenges: Reconvergent fanout / proving indistinguishable versus bounded unresolved
- Uncertainty: Can an exact test vector distinguish each separable pair with an independently replayable signature?
- Validation: Exhaustive truth tables on small circuits, equivalent faults, intentionally insufficient vectors. Conditions: local CPU and the inputs and runtime specified by the project.

### P13 · Die Atelier (B)

Solo players redesign die faces over a short contract campaign. Roll, allocate resources and refit faces between contracts. Persistent physical die-face replacement trades future roll distributions against current order rewards.

- Inputs and deliverables: Run seed and tactical choices to evolving dice, campaign outcome and replay.
- Differentiation: Separate from auction games by probability-shaping permanent die crafting.
- Challenges: Replay deterministic recovery / meaningful strategic tradeoffs
- Uncertainty: Can players choose distinct viable upgrades?
- Validation: Replay full seeded campaigns and compare alternative decisions. Conditions: local CPU and the inputs and runtime specified by the project.

### P14 · Sheet Ohms (F)

Teaching labs reduce four-terminal van der Pauw readings and inspect reciprocity before quoting sheet resistance. Import terminal labels, forward/reverse currents and voltage readings, then reconcile offsets and reciprocal configurations. Derive resistance from current reversal and solve the van der Pauw exponential equation robustly for unequal directional resistances.

- Inputs and deliverables: Raw signed V and I observations with terminal identities to per-configuration estimates and sheet resistance report.
- Differentiation: Unlike general resistor network solving, reduces a thin-sheet four-terminal measurement protocol.
- Challenges: Sign and orientation handling / stable nonlinear root for very unequal resistances
- Uncertainty: Can asymmetric, offset-contaminated readings yield the known sheet resistance?
- Validation: Analytic equal-R case, manufactured unequal cases and reciprocity failures. Conditions: local CPU and the inputs and runtime specified by the project.

### P15 · Pixel Opbook (G)

Image codec students inspect exactly how a QOI file decompresses and which operations cost bytes. Encode a raster, decode each opcode, inspect pixel history and compare a reference reader. QOI 64-entry hashed pixel cache, run and modular deltas over RGB(A) with per-op attribution and strict end-marker validation.

- Inputs and deliverables: QOI or portable raw sample to roundtripped pixel stream plus exact opcode byte/pixel ledger.
- Differentiation: Unlike PNG row-filter studies this explains QOI state transitions and cache collisions per pixel.
- Challenges: Modular signed differences / cache updates on runs and alpha changes
- Uncertainty: Do independent decoders agree for collision-heavy images and boundary runs?
- Validation: Official-format fixtures, external implementation cross-read, targeted truncation cases. Conditions: local CPU and the inputs and runtime specified by the project.

### P16 · Wind Triangle (C)

Sailing crews reconcile masthead apparent-wind logs with speed over ground and heading. Read a CSV leg, declare angle/speed conventions, recover true ground wind and optionally water-relative wind and export a trace. Rotate apparent wind-from vectors by vessel heading, add motion vectors by course and reference frame, preserve calm/unknown direction and cross-check reverse projection.

- Inputs and deliverables: Heading, COG/SOG and apparent angle/speed plus optional through-water motion to true vectors and diagnostic residuals.
- Differentiation: Distinct from drift timing or sailboat games, solves a measured rotating-frame velocity triangle with separate ground and water references.
- Challenges: Wind-from versus wind-to conventions / heading versus course due to leeway
- Uncertainty: Can a reconstructed vector regenerate the exact sensor reading across wraparound and calm?
- Validation: Hand-computed vector triangles and independent synthetic forward-projection tests across signed angles. Conditions: local CPU and the inputs and runtime specified by the project.

## Concurrent selections

The first pass encountered 64 existing claims. A new shared snapshot at `793bcaea543e7932ae97f1ccda7385f024bc028f` contained 240. Before claiming, seven preliminary proposals were withdrawn or changed after inspecting earlier mechanisms. These were unregistered candidates, so the batch had no prior claim on them.

| Slot | Preliminary direction | Earlier overlapping sequence | Selected direction |
|---|---|---|---|
| P05 | MIDI sustain-pedal note reconstruction | 181 | SHP-to-SHX index recovery |
| P06 | World-file calibration | 103 | ICC payload alias mapping |
| P07 | BibTeX crossref closure | 231 | DST needle-motion inspection |
| P10 | Cylindrical anamorphosis | 155 | Choreography cue dependencies |
| P11 | Probabilistic record linkage | 92 | Explainable learned byte-pair tokenization |
| P12 | Inertial vs transport logic simulation | 206 | Branch-preserving piece table |
| P14 | Nonogram solving and authoring | 185 | Inverse radial cam synthesis |

For P04 the estimand is the variance of a policy-difference estimator under controlled randomness, with independent-replication uncertainty. Earlier #228 studies the operational outcome of different queue arrangements. P16 constructs the next matching; #200 calculates tiebreak scores from completed games. P09 has curling takeouts, stone proximity and hammer scoring; historical racing and shunting games have different input and state transitions.

## 六个可独立取舍的候选

以下验证均为拟议试验，尚未实测。资料支持机制背景，候选的交互、规模与判据是本轮设计判断。

### 回班｜和上一班的自己合开一间搬运室（游戏）

- 用途、动作及机制。玩家把唯一一台移动升降台用到两处。先录六拍推车、呼叫或等待，再换一名工人进入同一轮。旧工人重放输入，每拍从同一快照统一判定资源占用。如果新操作提前叫走升降台，旧工人会扑空。从第一次分岔的一拍重录，直到交出货物。
- 区别。大多数时间回环谜题已有“和过去自己合作”的先例。本案的决策在于旧指令会因共享机器位置而失效，且允许只修复记录的一段后缀。[已有游戏实例 Playback](https://sidweston.itch.io/playback)
- 两个难点。明确两名工人同时叫梯时的裁决，让两种站位的玩家都看得出原因；让第三关真正需要改写后缀，避免靠一直等待过关。
- 未知与验证。失败是否读得懂比搜索树规模更关键。先用一张地图、两段六拍指令检验。枚举所有合法动作排除单人通关，再请初玩者仅凭失效记录定位冲突并修正。进入条件为两名工人与一部升降台足以出现两种机制不同的解。可留下可交换的解法记录和最短拍数证明。

### 四人先后｜用身体发出下一句群舞的提示（交互艺术）

- 用途、动作及机制。编舞者给四个简化人偶分派四拍原创动作，把“乙看见甲落臂后跨步”连作触发关系。拖迟甲的动作后，同时观看传至丙的延迟与丁保持的独立节拍。在同一个舞台正面与俯视图中比较段落，导出舞谱、提示清单及短循环预览。
- 区别。删去一个提示，会改变接下来的起舞顺序。创作对象是舞者对他人的注意与回应。研究背景是编舞者如何区分动作素材、提示与对齐关系。[Forsythe 与俄亥俄州立大学团队的工作说明](https://synchronousobjects.osu.edu/blog/introductory-essays-for-synchronous-objects/)
- 两个难点。运动插值要读得出落臂、转身、跨步三种提示；合成多个触发链时要说明哪位舞者正在等谁，尤其要找出互等导致的停滞。
- 未知与验证。先排齐舞、轮唱和断链三段，每段十六拍，分别给未看过舞谱的观察者播放，让其指出传递起点与第一次失接位置。若需持续阅读浮层才能辨认，优先调整姿态与停顿。进入条件为原创姿态与节拍规则各自成形且可逐拍查看，可供舞蹈课重排同一段落。

### 停驻角｜为机械橱窗设计凸轮（机械工程）

- 用途、动作及机制。规定一圈内木偶探头、停驻、退回的区间，调整升程、基圆和滚子尺寸，再逐角转动凸轮。界面从位移规律算出滚子中心节曲线，沿正确法线偏置得到工作轮廓，同时显示压力角和可能发生根切的区间。
- 区别。参与者从一个表演动作反求零件轮廓，再用独立接触回放查验动作。理想平面运动与机构类型均有明确前提。[卡内基梅隆大学《Cams》](https://www.scs.cmu.edu/~rapidproto/mechanisms/chpt6.html)
- 两个难点。节曲线到轮廓的法向符号、曲率及近奇点处理决定输出是否可信；正向验证需用几何接触重建位移，直接回放原指令会掩盖错误。
- 未知与验证。用恒半径、单段平滑升程、故意超大的滚子三组，计算整圈实测与目标最大位移差，核查第三组被标出。进入条件为只覆盖对心直动滚子从动件且有可手算的圆作为基准。不需硬件，可保存运动表和教学轮廓作对照。

### 留给人工｜给零件分拣台定复检份额（AI 评测）

- 用途、动作及机制。质检员查看普通、缺口和重影的合成零件小图，给固定的轻量分类器分配复检预算。改变拒判阈值后，分别记录机器接收率、所接收样本的错判率和人工队列长度。随后切换未用于选阈值的照明条件，展开错判的原图与得分。
- 区别。把“分对多少”变成“在这份复检预算下机器实际接下了哪些样本”。拒判率和已接收样本的风险是可区分的量。[Geifman 与 El-Yaniv 的选择性分类研究](https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html)
- 两个难点。生成图像时须按底图家族隔离训练、阈值选择与盲测；保留一组高分错例，使照明变化与模型置信度的关系可以检查。
- 未知与验证。准备两个冻结的测试批次和人工可复核真值，用手算小样核对风险、覆盖率及全拒时的无定义状态。比较同等复检量下按得分拒判与随机拒判。进入条件为固定模型至少产生两种可解释错例，且浏览器能本地跑完。产出是阈值选择记录、失败样本与复检队列。

### 两地一张借物单｜断网时谁借走了同一件道具（分布式系统）

- 用途、动作及机制。两个剧团库房都可以断网借道具。使用者分割联机状态，在两地先后修改同一件道具的依据与借主，任选顺序投递、重发变更。并排查看两份记录何时一致，又有哪些借用意图需要人裁决。可点选保留者，重联后验证双方都接受决议。
- 区别。两端字段最终显示相同借主仍可能保留两份冲突意图。把并发改写同一字段和改写不同字段放到同一故障剧本中。[Automerge 对并发字段更新的定义](https://automerge.org/docs/reference/documents/conflicts/)
- 两个难点。区分因果上先后覆盖与真正并发，保留来源；合并数据的确定性和“同一件道具只能归一位借主”的现场规则需要分开验证。
- 未知与验证。用互不冲突修改、重复投递、并发分配及事后裁决四份剧本。遍历两到三次变更的合法到达顺序，核对状态收敛、冲突可读且解决后不复活。进入条件为双副本、单件道具就足以复现争用。价值是得到可重演的解释材料，供开发者讨论离线业务语义。

### 议程由谁排｜同一轮剧目投票为何有三个赢家（数学／公共教育）

- 用途、动作及机制。三位策展人对三出戏保持固定的完整偏好。主持人仅调换两两淘汰的表决先后次序，先预测最后上演哪出，再揭开每轮的逐票比较。随后只改一张选票中的相邻两项，查看刚才的循环是否消失。
- 区别。观众能找出“只改议程即可改赢家”的最小证据，还能按人、按轮复核每一票。[斯坦福哲学百科《Social Choice Theory》的三项多数循环](https://plato.stanford.edu/entries/social-choice/)
- 两个难点。区分所有候选两两比较的多数关系与某次议程真正使用的比较；以姓名和连线的双重线索展示逐人投票，避免把集体循环误读成一人的矛盾偏好。
- 未知与验证。用 ABC、BCA、CAB 三张排序逐轮手算每次均为 2 比 1，枚举三种首轮配对，最后赢家应覆盖三出戏。再以三人相同排序验证议程独立。进入条件为可通过一次拖动复现与消除循环。可留下课堂用的逐轮表决题及答案。


A subsequent read also found SHP/SHX index checking, embroidery DST decoding, a persistent text buffer, inverse cam manufacture, and Ogg Opus chain durations already registered. Before any main development those directions became pocket-cube reachability, tenpin roll attribution, tensor reverse-mode accumulation, four-terminal sheet resistance reduction and a QOI opcode inspector. A third snapshot contained an algebraic-versus-geometric circle fit study; the first metrology slot was re-designed around *where to acquire observations* at a single fixed estimator. Its first study protocol remains a discarded discovery artifact, with no research delivery claimed for it. The backup pool and collision screening document choices made before remote acceptance.

## Additional distinct reserves

- **Blind edition collation.** A book conservator enters signature marks and observed leaf conjugacy to reconstruct a sewn gathering. Hard parts are cancellation leaves and incomplete observations. Test alternative feasible structures against an independently folded miniature. Requires physical or synthetic leaf observations, with explicitly marked uncertainty. Value is provenance, different from page imposition before printing.
- **Polarimeter unwrapping.** A student rotates a half-wave plate and fits a periodic analyzer signal with a documented ambiguity in retardance. Hard parts are periodic aliases and gain-offset confounding. Validate against analytic symmetries and an instrument-noise simulation, with no physical calibration claimed. Value is measurement literacy.
- **Chance of a spare.** A tabletop designer measures optimal draw/redraw rules from finite multisets with explicit Bayesian decision costs. Hard parts are information sets and tie witnesses. Compare all small decks to hand-built decision trees and run actual saved game paths. Value is tactical play and inspectable strategy.


Final review also found independent prior claims on the planned alphabetic tree benchmark, curling, bowling, tensor reverse-mode engine and Swiss-style tournament pairing. Before acceptance, their replacements became prefix-channel synchronization, simultaneous crossing-envelope tactics, barbell plate changes, stuck-at observability and apparent/true wind reconstruction respectively. These rejections and prototypes do not count toward the batch. P01 and P02 owners froze new protocols before evaluating the new hypotheses. P09 also restarted its reference and interface design. Final accepted slots above and the receipt are authoritative. The stable registration sequence is 642–657.
