# 自主研发实验室 · 20261201-deda2bae

16 个登记槽位中，16 个已有冻结源码和实测证据，16 个通过最终独立复验。可从表中打开精确版本以复现。工作分支与默认分支的保存回执分别核对。

登记序号 577—592。首轮历史核查覆盖 63 个已有作品。宿主含主控共 7 个活跃槽位。详见[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/f31c429fc633674160a9f4155c25e642ca0b9a72/registry/20261201-deda2bae)、[环境记录](environment.md)、[候选筛选](selection.md)和[逐项目版本](versions.json)。

| 槽位 | 项目及源码 | 类别 | 核心机制 | 研发状态 | 独立审查 |
|---|---|---|---|---|---|
| P01 | [遥测积分边界](https://github.com/juglanshutao-sudo/codex-random/tree/2790c69df309f65b785bc266121755d516ed47ce/slewbound-quadrature--deda--p01) | F | 积分相交的分段线性 Lipschitz 上下包络，量化缺测与抖动 | 独立复验通过，见版本回执 | [final-methods](reviews/P01/final-methods.md) · [final-repro](reviews/P01/final-repro.md) · [final-sources](reviews/P01/final-sources.md) · [methods](reviews/P01/methods.md) · [repro](reviews/P01/repro.md) · [sources](reviews/P01/sources.md) |
| P02 | [词库重启间距实验](https://github.com/juglanshutao-sudo/codex-random/tree/947511109cf39c7cd95158fb4f8197a02d410587/lexicon-restarts--deda--p02) | G | 字节串前缀差分、周期独立重启点二分加顺序解码；对照无压缩有序块及逐词检索预言机 | 独立复验通过，见版本回执 | [final-methods](reviews/P02/final-methods.md) · [final-repro](reviews/P02/final-repro.md) · [final-sources](reviews/P02/final-sources.md) · [methods](reviews/P02/methods.md) · [repro](reviews/P02/repro.md) · [sources](reviews/P02/sources.md) |
| P03 | [网格重排账本](https://github.com/juglanshutao-sudo/codex-random/tree/78e55c17e387478303d97ecc6b2e18792e587339/mesh-order-budget--deda--p03) | F | 逆 Cuthill–McKee 与原序及度排序，计半带宽、profile和预处理摊销 | 独立复验通过，见版本回执 | [final-methods](reviews/P03/final-methods.md) · [final-repro](reviews/P03/final-repro.md) · [final-sources](reviews/P03/final-sources.md) · [methods](reviews/P03/methods.md) · [repro](reviews/P03/repro.md) · [sources](reviews/P03/sources.md) |
| P04 | [双库补货前沿](https://github.com/juglanshutao-sudo/codex-random/tree/54feda50fd6062c8706c337e0859d36c693d90c4/pipeline-frontier--deda--p04) | F | 显式双运输管线、旧欠单优先、共同需求轨迹配对政策 | 独立复验通过，见版本回执 | [final-methods](reviews/P04/final-methods.md) · [final-repro](reviews/P04/final-repro.md) · [final-sources](reviews/P04/final-sources.md) · [methods](reviews/P04/methods.md) · [repro](reviews/P04/repro.md) · [sources](reviews/P04/sources.md) |
| P05 | [条纹留白尺](https://github.com/juglanshutao-sudo/codex-random/tree/66d47896410d322ea7a57b52fdfa0e8aec74ce55/quiet-stripes--deda--p05) | C | 跨扫描行灰阶二值化、护栏和奇偶校验反解13位编码、按模组计静区与分歧 | 独立复验通过，见版本回执 | [final](reviews/P05/final.md) · [product](reviews/P05/product.md) |
| P06 | [第十格记分簿](https://github.com/juglanshutao-sudo/codex-random/tree/a96aa8e751845b4e1f8502071f4b5171b4d1b4b0/tenth-frame--deda--p06) | C | 按球架组与第十格补球状态机记账，维护未结奖励对后续投球的依赖 | 独立复验通过，见版本回执 | [final](reviews/P06/final.md) · [product](reviews/P06/product.md) |
| P07 | [样式继承检视器](https://github.com/juglanshutao-sudo/codex-random/tree/5b62d4e42b4ac1e68893b92e73cf176d389557c1/style-descent--deda--p07) | D | 解析 ODF 段落样式族、样式继承和自动样式覆盖，保留来源链并检测循环与悬空引用 | 独立复验通过，见版本回执 | [final](reviews/P07/final.md) · [product](reviews/P07/product.md) |
| P08 | [歌单迁移簿](https://github.com/juglanshutao-sudo/codex-random/tree/2da0051153d2259485b5e746f83d43818e7a0cce/playlist-resettle--deda--p08) | C | 保序路径后缀层次匹配、人工歧义解决、安全相对路径与重新读取验证 | 独立复验通过，见版本回执 | [final](reviews/P08/final.md) · [product](reviews/P08/product.md) |
| P09 | [归子俱乐部](https://github.com/juglanshutao-sudo/codex-random/tree/8ae04934a0bc08a191bac07d8055df1d7a9cc96f/bearoff-club--deda--p09) | B | 不同骰序的合法走法枚举、必须尽用点数与高骰优先、超点脱子和双骰四步、先脱尽胜 | 独立复验通过，见版本回执 | [final](reviews/P09/final.md) · [product](reviews/P09/product.md) · [visual](reviews/P09/visual.md) |
| P10 | [半词客厅](https://github.com/juglanshutao-sudo/codex-random/tree/56b6dd6cc448195286986fd59b13ce77dfb8607c/prefix-parlor--deda--p10) | B | 不完整公开词片段的挑战/举证、最短成词约束、可核查词典树策略和多局结算 | 独立复验通过，见版本回执 | [final](reviews/P10/final.md) · [product](reviews/P10/product.md) · [visual](reviews/P10/visual.md) |
| P11 | [颗粒年鉴](https://github.com/juglanshutao-sudo/codex-random/tree/8d4f25592a19b2b9db3546e697d42156ff6dd2b1/grain-almanac--deda--p11) | A | 种子化颗粒调度、重叠加窗、立体声声像与包络 | 独立复验通过，见版本回执 | [final](reviews/P11/final.md) · [product](reviews/P11/product.md) |
| P12 | [焦散光谱册](https://github.com/juglanshutao-sudo/codex-random/tree/c05508111d79e9e732622cfdc8aa965e6349dd93/catacaustic-folios--deda--p12) | A | 参数曲线法线反射、相邻光线求交和有限曝光积累 | 独立复验通过，见版本回执 | [final-visual](reviews/P12/final-visual.md) · [final](reviews/P12/final.md) · [product](reviews/P12/product.md) · [visual](reviews/P12/visual.md) |
| P13 | [分枝数组档案](https://github.com/juglanshutao-sudo/codex-random/tree/c6e7f0752eb6f696195dc4a3685cd67c30d25716/branch-array--deda--p13) | G | 持久化树路径复制、利用子树共享剪枝、三方合并输出冲突区间 | 独立复验通过，见版本回执 | [final](reviews/P13/final.md) · [product](reviews/P13/product.md) |
| P14 | [伴随磁带](https://github.com/juglanshutao-sudo/codex-random/tree/e8d36f2f9b4fbc3c60b1bff8b1b6a3de65f9abb7/adjoint-tape--deda--p14) | G | 小型反向模式自动微分磁带、共享子表达式梯度累加、广播的反向归约与方向导数交叉检查 | 独立复验通过，见版本回执 | [final](reviews/P14/final.md) · [product](reviews/P14/product.md) |
| P15 | [逐格曝光单](https://github.com/juglanshutao-sudo/codex-random/tree/1c1fabad6039cbff783c24d2c5d656dd261a5fb4/exposure-ledger--deda--p15) | D | 分层摄影表将保持格/换画/空格与原始图稿映射为离散帧 | 独立复验通过，见版本回执 | [final](reviews/P15/final.md) · [product](reviews/P15/product.md) · [visual](reviews/P15/visual.md) |
| P16 | [双泊松赛果台](https://github.com/juglanshutao-sudo/codex-random/tree/a8e66a99d5364151070d20038b0e9c86c8776183/scoreline-workshop--deda--p16) | E | 两个进球数的有正则泊松对数线性模型，主场项和对手攻防拆解，留出概率评分及冷队回退 | 独立复验通过，见版本回执 | [final](reviews/P16/final.md) · [product](reviews/P16/product.md) |

共有四个探索项目 P01—P04。需求驱动项目的公开依据与推断范围见各自 README 和设计材料。最终配额只计入完成独立复验且已核实交付的项目。

## 从哪里开始

- 想玩一局，打开归子俱乐部本地网页。从一手有多种合法骰序的残局开始，走完后在回放里比较。
- 想看作品，先看焦散光谱册的动态版，再听颗粒年鉴末章。两者都附可编辑配方和确定性渲染入口。
- 想复核研究，打开双库补货前沿的季节翻相实验。从逐期欠单可以看出，首次恢复后还会再次积欠。

## 每项体验与实测

| 槽位 | 可以尝试的操作 | 实际观测及证据 |
|---|---|---|
| P01 | 给两次相同读数加一个缺口，查看在限定量程和变化速度下真正可能的总量。 [体验](../../../slewbound-quadrature--deda--p01/evidence/demo.json) | 每个原始缺口至多补一个等成本中点。原 576 个积分案例可复现，新增 212 个预算条件与独立数值优化的最大差为 1.78×10⁻¹⁵。 [实测](../../../slewbound-quadrature--deda--p01/evidence/priorities.json) |
| P02 | 调整词库重启间距，比较少存的字节和一次点查多读的键。 [体验](../../../lexicon-restarts--deda--p02/evidence/extended.csv) | 从 IANA tzdb 2026c 重提 312 个名称，执行 131,072 次扩展点查。k=16 使该词库比完整词格式小 33.97%，热点和均匀查询对间距的偏好相反。 [实测](../../../lexicon-restarts--deda--p02/evidence/extended.csv) |
| P03 | 在网格和居中星图间切换，观察带宽、下轮廓和乘法耗时何时朝相反方向变化。 [体验](../../../mesh-order-budget--deda--p03/evidence/results.md) | 65 个案例产生 195 行可复算结构结果。512² 网格一次独立计时的固定输入和链式乘法各约 156、171 次回本，具体数值随机器和运行变化。 [实测](../../../mesh-order-budget--deda--p03/evidence/workload/summary.csv) |
| P04 | 重放季节突变后的订单与积欠，观察总体平均值会掩盖的失败区间。 [体验](../../../pipeline-frontier--deda--p04/evidence/study.png) | 重算 72 条轨迹。48 期内达到连续 12 期清欠的次数为季节策略 24/24、修正策略 18/24、均值策略 0/24；达到后仍可再积欠。 [实测](../../../pipeline-frontier--deda--p04/evidence/recovery.json) |
| P05 | 拿那张能正常解码的条码样稿测静区，再看格内缺墨的位置。 [体验](../../../quiet-stripes--deda--p05/samples/offcenter.png) | 平移打样由识读漏判改善到 80/80，另在同一幅图的一条扫描行定位到两像素缺墨和一像素多墨。 [实测](../../../quiet-stripes--deda--p05/evidence/v3-after.txt) |
| P06 | 重开 150 分教学局，更正第三格，检查前一格红利和本格得分怎样一起改变。 [体验](../../../tenth-frame--deda--p06/evidence/demo.txt) | 从 USBC 150 分教学例重开、更正至 152 分，复核历史修订；满分局预演得到 278 分且原账本未写入。 [实测](../../../tenth-frame--deda--p06/evidence/v2-v3-demo.txt) |
| P07 | 两份 ODT 看起来缩进相同，逐层查明格式声明已从直接样式移回模板。 [体验](../../../style-descent--deda--p07/evidence/v3-writer.txt) | 12 项 CLI 测试通过，重跑自动样式作用域反例并由 Writer 排版和重存对照。样例中的继承值 2 cm 和 Writer 呈现的 1 cm 在报告中分别保留。 [实测](../../../style-descent--deda--p07/evidence/v3-writer.txt) |
| P08 | 搬动一套带同名录音的小曲库，手工定案、保序导出，再逐首重开。 [体验](../../../playlist-resettle--deda--p08/evidence/v3.txt) | 完全改名的重复录音可人工确认两次、移动整库并按原顺序重开，内容变动后拒绝导出；HLS、空歌单及残缺迁移簿均给出失败结果。 [实测](../../../playlist-resettle--deda--p08/evidence/v3.txt) |
| P09 | 掷骰安排脱子次序，同电脑完成一局，从回放查哪一步改变了残局。 [体验](../../../bearoff-club--deda--p09/evidence/desktop.png) | 83 种三子以内的棋盘和 36 种有序掷骰共 2,988 种组合，独立最优值对照中，从 394 个次优选择降到 0。 [实测](../../../bearoff-club--deda--p09/evidence/exact-hint.png) |
| P10 | 在有限词库里延长字头，分辨何时该继续、诈唬或要求对手举出证词。 [体验](../../../prefix-parlor--deda--p10/evidence/lesson.png) | 完整词库与 Ada 的有限记忆共核对 6,994 条可达落字。实机终端可从旧对局比较 CLA 后接 N 与接 S 两种结果。 [实测](../../../prefix-parlor--deda--p10/evidence/lesson.png) |
| P11 | 对照同一音源的三章声景；打开事件表，把听到的一粒声音追溯到原声帧。 [体验](../../../grain-almanac--deda--p11/album/03-silt.wav) | 三章原创立体声共 48 秒。对照段与末章经 FFplay 数字输出复核至 PCM 样本；另附同一音源的颗粒参数谱、事件表与音头对照。 [实测](../../../grain-almanac--deda--p11/album/03-silt.wav) |
| P12 | 观看曲镜造成的焦散在一周摆动中变形，用同一配方重新印出图版。 [体验](../../../catacaustic-folios--deda--p12/editions/02-suture.webp) | 新增二次撞镜截断，401 条代表性光线中有 357 条提前结束。圆镜弦长独立解析对照的最大误差为 1.875×10⁻⁶ 左右；随附 48 帧循环图版。 [实测](../../../catacaustic-folios--deda--p12/editions/02-suture.webp) |
| P13 | 从共享版本分开修改同一数组，把真正冲突的格子与可自动合并的修改分开。 [体验](../../../branch-array--deda--p13/evidence/demo.jsonl) | 相同值的两份独立 4,096 格数组比对从 8,191 次节点访问降至 1 次；密集差异仍需 8,191 次。12 个只读查询共享一次 96 事件重放。 [实测](../../../branch-array--deda--p13/evidence/v3-diff.jsonl) |
| P14 | 沿计算图重放每条边的反向贡献，核对一个变量被重复使用时的梯度。 [体验](../../../adjoint-tape--deda--p14/evidence/demo.txt) | 6×10 个偏导逐项对照显式公式，中心差分最大偏差 4.44×10⁻¹⁰；完整 Jacobian 定位出在单方向检查中正好抵消的两个错误坐标。 [实测](../../../adjoint-tape--deda--p14/evidence/jacobian.json) |
| P15 | 只画几张素材，编辑分层摄影表控制每格曝光，逐帧核对导出。 [体验](../../../exposure-ledger--deda--p15/evidence/tide-signal.png) | 32 格 APNG 逐格用 FFmpeg 解码比较；未闭合引号能定位到第 7 格和对应物理行。可打印校样为 4 页 A4，另以 5 层镜头检验了 8 页分页。 [实测](../../../exposure-ledger--deda--p15/evidence/tide-signal-proof.pdf) |
| P16 | 用第一赛季拟合攻防，再逐场检查第二赛季的概率和新队回退。 [体验](../../../scoreline-workshop--deda--p16/evidence/online/report.json) | 760 场真实赛果，380 场留出，120 个比赛日按时间重训。同组比分平均负对数似然从 3.21977 降至 3.11012，同时有 164 场单场损失增加。 [实测](../../../scoreline-workshop--deda--p16/evidence/online/report.json) |

## 配额与依据

探索项目通过最终独立复验 4/4 项。四项分别研究可达积分与补测、前缀压缩的逻辑读取成本、稀疏重排的回本条件和双阶库存的持续恢复。完整结论与适用边界见上表对应的三份最终研究评审。

下列 6 项按具体使用者、任务和公开工作流计入需求核查，其中 6 项通过独立复验。来源可追查至手册、标准、数据集或使用者记录。需求强度没有通过用户访谈或市场规模调查测定。

- P05　标签打样的静区测量和印刷前栅格检查，依据 GS1 放置规范、Inkscape 与 ReportLab 的实际条码生成工作流。 [来源与适用范围](../../../quiet-stripes--deda--p05/docs/design.md)
- P06　记分员按格核查和更正积分，依据 USBC 教学局、IBF 规则和 Brunswick 柜台纠错手册。 [来源与适用范围](../../../tenth-frame--deda--p06/docs/brief.md)
- P07　排版者从段落找到格式来源，依据 Writer 样式检查器、Pandoc 参考模板流程及 ODF 的继承条款。 [来源与适用范围](../../../style-descent--deda--p07/docs/design.md)
- P08　媒体收藏者搬动文件或重命名后找回歌单，依据 Mp3tag 使用者记录、MediaMonkey 缺失曲目确认流程及 beets。 [来源与适用范围](../../../playlist-resettle--deda--p08/docs/research.md)
- P15　动画作者调整保持格和空曝光并逐格重拍，依据 OpenToonz 摄影表、Krita 关键姿势流程及 APNG 定时规范。 [来源与适用范围](../../../exposure-ledger--deda--p15/docs/design.md)
- P16　记录者用赛季表格拟合并回填预测，依据 openfootball 的公开赛果、Football-Data 的表格流程及可复演的足球建模案例。 [来源与适用范围](../../../scoreline-workshop--deda--p16/docs/design.md)

## 执行与复核

16 个项目由 16 名不同的同号子智能体负责。主控与子智能体合计最多 7 个同时活跃，开发和复验按槽位回收分波运行。四个探索项目分别交由三名独立评审检查既有工作、方法实现和复现反例。其他十二项各有一名独立产品评审。共六名独立评审承担二十四份项目责任，角色和运行结果均可从上表打开。

每个项目的 README 给出安装或本地运行命令。版本回执将冻结源码、项目树和终审对应起来。V0 与部分 V2 随后续提交一起保存，其独立试验、失败输出与修复对照保留在项目内。主控从冻结目录实际运行的命令与原始输出在[复跑记录](checks/)；各项审查在[独立档案](reviews/)。

另在含空格的新目录运行了 35 条便携性抽检命令，包含条码污损样稿按约定退出 1 的情形。[各槽位命令及预期结果](portability.md)

从含 Git 历史的默认分支克隆，在仓库根运行 `python _lab/batches/20261201-deda2bae/verify_release.py --catalog`，可以核对 16 项代码提交、项目树、最终评审、复跑输出与公共索引。

[批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-deda2bae) · [登记状态与默认分支交付回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-deda2bae) · [全仓库分类索引](../../catalog/README.md)
