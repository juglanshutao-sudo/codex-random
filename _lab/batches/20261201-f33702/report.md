# 20261201-f33702 批次交付报告

**16 / 16 已交付。** 16 项覆盖说明书的 A—G 七类。4 项探索均完成三种独立评审职责，9 项具备可追溯的需求依据。16 份源码、启动入口、演示、独立评审与整批复跑日志已在默认分支逐一核实。[已核实的交付代码与评审快照](https://github.com/juglanshutao-sudo/codex-random/tree/a225b37658368f19510e9e73b6a303394fcf8e88) · [带截图的作品目录](gallery.md)

## 从哪里开始

- 想直接动手，打开 **P13 Carbon Rubbing Atlas**，点 Start blank 开一张空白印纸，沿两个方向来回擦过同一处。保存笔触配方，就能在另一窗口复现这张印样。[启动与样张](../../../carbon-rubbing--f33702--p13/README.md)
- 想复现一项被推翻的假设，打开 **P02 Stefan Front Bench**，先看 Ste = 3、32 单元、t = 0.01 的配对，再从原始参数重算。更窄的相变温区把该例的绝对前沿误差从 0.000880 提高到 0.002309。[反例与离线实验](../../../stefan-front--f33702--p02/README.md)
- 想检查真实数据，打开 **P06 Service Almanac** 的 Cairns 圣诞清单，挑一条线路从总数追到日历例外。110N 的跨午夜流水能帮助区分服务日和乘客看到的日期。[班表快照和命令](../../../service-almanac--f33702--p06/README.md)

## 逐项结果

项目名链接到含启动方式和依赖的源码目录。评审文件给出首次发现、修正、复测方式和所用版本。

| 槽位与项目 | 类别 | 状态 | 可以验证的机制、结果及范围 | 实测材料与独立评审 |
|---|---|---|---|---|
| P01 [KnotBudget](../../../knot-budget--f33702--p01/) | G 基础系统 | 已交付 | 比较在线切段与有理数动态规划。等距四点 0、0、3、3 在容差 1 下，贪心用了三段，最优只需一段。误差只衡量已采样时刻。 | [四点反例](../../../knot-budget--f33702--p01/evidence/four-fit.json) · [评审](../../../knot-budget--f33702--p01/docs/reviews/README.md) |
| P02 [Stefan Front Bench](../../../stefan-front--f33702--p02/) | F 工程科研 | 已交付 | 用焓有限体积追踪熔化前沿，同时对照尖锐与有限温区的连续相似解。108 次减半温区有 15 次让误差增大，减半时间步后反例仍在。结论限于声明的一维模型。 | [逐对误差](../../../stefan-front--f33702--p02/data/halvings.csv) · [评审](../../../stefan-front--f33702--p02/docs/reviews/README.md) |
| P03 [Alphabetic Press](../../../alphabetic-press--f33702--p03/) | G 基础系统 | 已交付 | 改变词频顺序后编解码同一条消息。五词示例自由编码共需 60 位，保持词序需 70 位。对 256 符号递增权重，单调切点优化把 2,796,160 次比较降至 63,009。位数未含码本开销。 | [树形与计算量](../../../alphabetic-press--f33702--p03/evidence/scaling.csv) · [评审](../../../alphabetic-press--f33702--p03/docs/reviews/README.md) |
| P04 [Periapsis Bench](../../../periapsis-bench--f33702--p04/) | F 工程科研 | 已交付 | 比较椭圆近拱点的方程残差、位置与真近点角。40 例中有 22 例满足残差阈值 10⁻¹⁴ rad，方向误差仍超过 10⁻⁶ rad。十六进制输入可重现符号舍入，参考精度按极小输入自适应。 | [近拱点压力试验](../../../periapsis-bench--f33702--p04/evidence/bracket_stress.csv) · [评审](../../../periapsis-bench--f33702--p04/docs/reviews/README.md) |
| P05 [Tie Ledger](../../../tie-ledger--f33702--p05/) | C 实用软件 | 已交付 | 逐音符核对 MusicXML 播放与印刷延音端点。真实 Fauré 谱片段中两个 E♭5 在两条通道上都闭合。对无法区分的同音声部，报告候选及必有缺口的下界，保留编辑判断空间。 | [原谱核查输出](../../../tie-ledger--f33702--p05/evidence/faure.txt) · [评审](../../../tie-ledger--f33702--p05/docs/reviews/README.md) |
| P06 [Service Almanac](../../../service-almanac--f33702--p06/) | C 实用软件 | 已交付 | 按线路追查 GTFS 节日例外和跨午夜始发。Cairns 同一快照里，普通周五与圣诞节的服务日始发数为 721、429，民用日为 719、429。频率班相位不明时给出区间。数据来自排班。 | [圣诞线路清单](../../../service-almanac--f33702--p06/evidence/cairns-christmas.txt) · [评审](../../../service-almanac--f33702--p06/docs/independent-review.md) |
| P07 [Quire Witness](../../../quire-witness--f33702--p07/) | C 实用软件 | 已交付 | 按出处与确信度重建册帖，区分缺叶、替叶和未确定配对。馆藏 MS Nn.2.41 的缺失叶码 509 定位到第 53 帖第 7 位，保留原材料缺失的事实。纸面输出做过矢量和栅格检查。 | [缺叶码追溯](../../../quire-witness--f33702--p07/evidence/nn241-lookup.json) · [评审](../../../quire-witness--f33702--p07/docs/reviews/README.md) |
| P08 [Dice Foundry](../../../dice-foundry--f33702--p08/) | D 创作工具 | 已交付 | 按面签库存组装互相克制的骰组，计算一次换签的收益。样例 38 类互换中，最弱边维持 19/36，排序第三的胜率由 20/36 升到 21/36。接缝经过三维折叠计算。 | [可打印骰组](../../../dice-foundry--f33702--p08/proof/table-kit/table-kit.pdf) · [评审](../../../dice-foundry--f33702--p08/docs/reviews/README.md) |
| P09 [Segment Ring Press](../../../segment-ring--f33702--p09/) | D 创作工具 | 已交付 | 输入木碗内外径和短料，逐片核对两端楔损、斜锯缝与跨板分配。四页 A4 拼样各有 10 mm 重叠，栅格化后四处接缝逐通道一致。实际锯切和打印缩放尚待工坊测量。 | [四页拼样](../../../segment-ring--f33702--p09/evidence/A4-four-sheets.png) · [评审](../../../segment-ring--f33702--p09/docs/reviews/README.md) |
| P10 [Mileage Intervals](../../../mileage-intervals--f33702--p10/) | E AI 工作流 | 已交付 | 按训练、校准和年代测试集拆分真实汽车资料，检验油效预测区间能否迁移。默认历史测试命中 60/62，后期 57/89。逐行保存超出模型适用范围的拒答，区分全部样本与实际发出区间的覆盖。 | [拒答压力试验](../../../mileage-intervals--f33702--p10/evidence/support-stress.txt) · [评审](../../../mileage-intervals--f33702--p10/docs/reviews/README.md) |
| P11 [Cantilever Club](../../../cantilever-club--f33702--p11/) | B 完整游戏 | 已交付 | 挑选梁块并移动配重，观察每个接触面承受的上方整叠力矩。例题顶层仍平衡，下层接缝已经失稳。翻转同一块配重即可比较两种结果并导出九行矩表。验证覆盖默认关卡。 | [同一步配重对照](../../../cantilever-club--f33702--p11/evidence/joint-study.png) · [评审](../../../cantilever-club--f33702--p11/docs/reviews/README.md) |
| P12 [Turning Mill](../../../turning-mill--f33702--p12/) | B 完整游戏 | 已交付 | 在 24 点棋盘转动载有双方棋子的轨道。三个残局各有唯一达标转法。可回看 18 条转动分支，或重演种子 556 的 78 手对局。电脑按有限搜索应手。 | [残局解答界面](../../../turning-mill--f33702--p12/evidence/solution.png) · [评审](../../../turning-mill--f33702--p12/docs/reviews/README.md) |
| P13 [Carbon Rubbing Atlas](../../../carbon-rubbing--f33702--p13/) | A 交互作品 | 已交付 | 从白纸开始，用不同方向和压力拓出贝壳、叶脉或螺纹。同一配方跨桌面和手机模拟视口重开后像素一致。在 60% 压力对照中，上坡正反向平均占墨分别为 13.59% 和 8.97%。模型尚无实物标定。 | [34 笔印样](../../../carbon-rubbing--f33702--p13/evidence/sample-print.png) · [评审](../../../carbon-rubbing--f33702--p13/docs/reviews/README.md) |
| P14 [Ratio Foundry](../../../ratio-foundry--f33702--p14/) | F 工程科研 | 已交付 | 按齿数和实物份数寻找达到目标传动比容差的最少级数。16 件库存有 3,090,236 个合法分配，到第五级才达到相对误差 1/4000。优化前后各级最优比和见证相同。安装与强度需另行核定。 | [五级齿轮配置](../../../ratio-foundry--f33702--p14/evidence/workshop.txt) · [评审](../../../ratio-foundry--f33702--p14/docs/reviews/README.md) |
| P15 [Journal Kiln](../../../journal-kiln--f33702--p15/) | G 基础系统 | 已交付 | 逐字节切断含三次提交的日志，观察最后完整批次的可见性和修复边界。303 个截断点、2,416 个单比特变化覆盖一个 302 字节样例，另在九个时点实际杀死进程后重开。验证不含设备掉电。 | [终止进程与重开台账](../../../journal-kiln--f33702--p15/evidence/crash-windows.json) · [评审](../../../journal-kiln--f33702--p15/docs/reviews/README.md) |
| P16 [Vernier Paperworks](../../../vernier-paperworks--f33702--p16/) | D 创作工具 | 已交付 | 用顺向与逆向游标的吻合线反推出位移区间。示例理想读数 18.25 mm。副尺模拟放大 1% 时，顺向解为 17.935–17.98 mm，逆向两组观测在相同容差下不相容。 | [纸质游标套件](../../../vernier-paperworks--f33702--p16/examples/print/kit.pdf) · [评审](../../../vernier-paperworks--f33702--p16/docs/reviews/README.md) |

## 谁开发，谁核查

主智能体 /root 负责选题、登记、整合、修正跨评审问题和默认分支验收。Linux x86-64 工作区同时提供 7 个代理槽，主智能体占 1 个，其余 6 槽分波承担负责人和评审任务。P01 至 P16 分别由 /root/p01 至 /root/p16 首任负责。恢复会话后，visual_and_gear 接续了 P14，journal_owner 接续了 P15 并修复 P10 审计契约，finish_vernier 接续了 P16。共享 Git 写入由主智能体在独立工作区串行完成。运行涉及 Python、Node.js、Chromium、Playwright 和各项目列明的图形工具。[执行约定](plan.md)

四个探索项目均覆盖问题与已有工作、方法与实现、复现与反例三种独立角色。P01 的报告来自 p06、research_review_a、research_review_b。P02 来自 p01、p03、research_review_a。P03 来自 p08、p09、p10。P04 来自 p03、p01、p02、research_review_b。任务名均省略共同前缀 /root/。普通项目的签名、盲评及追加复测列在各行评审文件中。P11、P12、P13 都保留了先看截图的意见和修正后的可操作界面。物理手机、打印机、实际木料和齿轮、纸质游标及掉电硬件超出本次验证条件。

## 需求与对照证据

九项具备可查的工作或教学需求。P05 有制谱交换样本，P06 有节假日核查指南及真实班表，P07 有馆藏叶码与册帖描述，P08 有设计非传递骰子的课程，P09 有木工社团的排料流程，P10 有基于真实汽车资料的油效回归课程，P14 有挂轮工具及库存目录，P15 有键值引擎课程和公开崩溃测试实践，P16 有游标讲义与制造商示例。其中五项有专业实践记录，四项有教学活动记录。[逐项一手来源和适用范围](demand-evidence.md)本批未开展用户访谈或课堂、工坊采用率测量。

- **制谱交换。** MusicXML 4.0 分开规定播放与谱面延音。P05 分别审计两条链，用 LilyPond 样谱复核。复杂排版仍需制谱软件。[需求与参照](../../../tie-ledger--f33702--p05/README.md)
- **挂轮设计。** Ride The Gear Train 接受机床、目标螺距和容差。P14 接受用户换算好的理想比值，提供物料清单、方向和误差档位。丝杠螺距转换及实际配装仍需单独处理。[逐项比较](../../../ratio-foundry--f33702--p14/docs/references.md)
- **日志恢复。** SQLite 的公开测试记录了崩溃后的事务核查。P15 在九个写入、刷新和替换时点终止真实进程，再由新进程重开，操作系统和本地文件系统仍在运行。[协议与故障试验](../../../journal-kiln--f33702--p15/README.md)

## 共同登记与复现

历史盘点以 36bfbe02b95d71303c9b3cf0722eaac99f820d70 为基线，覆盖 63 个已有项目。登记发生快进竞争后，重新读取当时的 544 条记录，按目标、机制和可行解集排除重叠题目。本批被接纳的登记序号为 545–560，登记提交为 18160bbc6c0f5a8f3b3c82baff0239749d0edb1b。未接纳的备选均不计项目数。[历史目录](../../catalog/history-36bfbe0.json) · [候选权衡](candidates.md) · [近似题判别](coordination-audit.md) · [逐槽登记回执](registration.txt)

主智能体在同一代码版本的 16 份独立干净归档中运行了各项目声明的验证命令。每份日志均保留原始输出和退出码。可从项目目录运行 project.json 的 `verify` 命令重做相应检查，从 `run` 命令进入示例或本地应用。[16 份实际验收日志](verification/README.md) · [测试代码版本](https://github.com/juglanshutao-sudo/codex-random/tree/c7bbf345c8fc36df4e8dd87c8f26f99bb3d77b31)

默认分支在 [交付代码快照](https://github.com/juglanshutao-sudo/codex-random/commit/a225b37658368f19510e9e73b6a303394fcf8e88) 下包含 16 个目录及完整评审。已逐一比对冻结评审版本和交付代码；P09 在复核后增加一项库存回归测试。各项目 project.json 的 reviewed_commit 指向独立复核版本，delivery_commit 指向首先核实该项目交付材料的默认分支提交。最终状态也可从本批工作分支及共同登记得到。[批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-f33702) · [16 份共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-f33702)
