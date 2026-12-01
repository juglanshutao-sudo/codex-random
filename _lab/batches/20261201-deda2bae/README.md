# 自主研发实验室 · 20261201-deda2bae

16 个登记槽位中，16 个已有冻结源码和实测证据，0 个通过最终独立复验。可从表中打开精确版本以复现。工作分支与默认分支的保存回执分别核对。

登记序号 577—592。首轮历史核查覆盖 63 个已有作品。宿主含主控共 7 个活跃槽位。详见[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/f31c429fc633674160a9f4155c25e642ca0b9a72/registry/20261201-deda2bae)、[环境记录](environment.md)、[候选筛选](selection.md)和[逐项目版本](versions.json)。

| 槽位 | 项目及源码 | 类别 | 核心机制 | 研发状态 | 独立审查 |
|---|---|---|---|---|---|
| P01 | [遥测积分边界](https://github.com/juglanshutao-sudo/codex-random/tree/bca22cd49d17c11ac9da0f1b8fe5354dbeb9eee3/slewbound-quadrature--deda--p01) | F | 积分相交的分段线性 Lipschitz 上下包络，量化缺测与抖动 | V1 已冻结待验 | [methods](reviews/P01/methods.md) · [repro](reviews/P01/repro.md) · [sources](reviews/P01/sources.md) |
| P02 | [词库重启间距实验](https://github.com/juglanshutao-sudo/codex-random/tree/947511109cf39c7cd95158fb4f8197a02d410587/lexicon-restarts--deda--p02) | G | 字节串前缀差分、周期独立重启点二分加顺序解码；对照无压缩有序块及逐词检索预言机 | V3 已冻结待验 | [methods](reviews/P02/methods.md) · [repro](reviews/P02/repro.md) · [sources](reviews/P02/sources.md) |
| P03 | [网格重排账本](https://github.com/juglanshutao-sudo/codex-random/tree/78e55c17e387478303d97ecc6b2e18792e587339/mesh-order-budget--deda--p03) | F | 逆 Cuthill–McKee 与原序及度排序，计半带宽、profile和预处理摊销 | V3 已冻结待验 | [methods](reviews/P03/methods.md) · [repro](reviews/P03/repro.md) · [sources](reviews/P03/sources.md) |
| P04 | [双库补货前沿](https://github.com/juglanshutao-sudo/codex-random/tree/54feda50fd6062c8706c337e0859d36c693d90c4/pipeline-frontier--deda--p04) | F | 显式双运输管线、旧欠单优先、共同需求轨迹配对政策 | V3 已冻结待验 | [methods](reviews/P04/methods.md) · [repro](reviews/P04/repro.md) · [sources](reviews/P04/sources.md) |
| P05 | [条纹留白尺](https://github.com/juglanshutao-sudo/codex-random/tree/66d47896410d322ea7a57b52fdfa0e8aec74ce55/quiet-stripes--deda--p05) | C | 跨扫描行灰阶二值化、护栏和奇偶校验反解13位编码、按模组计静区与分歧 | V3 已冻结待验 | [product](reviews/P05/product.md) |
| P06 | [第十格记分簿](https://github.com/juglanshutao-sudo/codex-random/tree/30a95168b7d5896f34635206f2c70477640a4b77/tenth-frame--deda--p06) | C | 按球架组与第十格补球状态机记账，维护未结奖励对后续投球的依赖 | V1 已冻结待验 | [product](reviews/P06/product.md) |
| P07 | [样式继承检视器](https://github.com/juglanshutao-sudo/codex-random/tree/55c8e4adfbfb8352b5f230dff97cefd574aca023/style-descent--deda--p07) | D | 解析 ODF 段落样式族、样式继承和自动样式覆盖，保留来源链并检测循环与悬空引用 | V1 已冻结待验 | [product](reviews/P07/product.md) |
| P08 | [歌单迁移簿](https://github.com/juglanshutao-sudo/codex-random/tree/80a30c96339a04b9450b4370d83eb8a0c2c1ee07/playlist-resettle--deda--p08) | C | 保序路径后缀层次匹配、人工歧义解决、安全相对路径与重新读取验证 | V1 已冻结待验 | [product](reviews/P08/product.md) |
| P09 | [归子俱乐部](https://github.com/juglanshutao-sudo/codex-random/tree/778cb10ee3fd7aead532b04d8657fac7d8f039a2/bearoff-club--deda--p09) | B | 不同骰序的合法走法枚举、必须尽用点数与高骰优先、超点脱子和双骰四步、先脱尽胜 | V1 已冻结待验 | [product](reviews/P09/product.md) · [visual](reviews/P09/visual.md) |
| P10 | [半词客厅](https://github.com/juglanshutao-sudo/codex-random/tree/dd7fd502a6d5d2ff0e555eae71d499cc428ffad8/prefix-parlor--deda--p10) | B | 不完整公开词片段的挑战/举证、最短成词约束、可核查词典树策略和多局结算 | V1 已冻结待验 | [visual](reviews/P10/visual.md) |
| P11 | [颗粒年鉴](https://github.com/juglanshutao-sudo/codex-random/tree/ce31087e812ff8116ff3cd7feef9f1ad199df930/grain-almanac--deda--p11) | A | 种子化颗粒调度、重叠加窗、立体声声像与包络 | V1 已冻结待验 | 待审 |
| P12 | [焦散光谱册](https://github.com/juglanshutao-sudo/codex-random/tree/fd6820d91ae73c5e45a9fc500359567ad5bc0896/catacaustic-folios--deda--p12) | A | 参数曲线法线反射、相邻光线求交和有限曝光积累 | V1 已冻结待验 | [visual](reviews/P12/visual.md) |
| P13 | [分枝数组档案](https://github.com/juglanshutao-sudo/codex-random/tree/bac4d2b7b655c1780925a8fc6e13d889d5220cb8/branch-array--deda--p13) | G | 持久化树路径复制、利用子树共享剪枝、三方合并输出冲突区间 | V1 已冻结待验 | [product](reviews/P13/product.md) |
| P14 | [伴随磁带](https://github.com/juglanshutao-sudo/codex-random/tree/f3dffd6cc51bc5d611ed09577fcb0ef300025fb1/adjoint-tape--deda--p14) | G | 小型反向模式自动微分磁带、共享子表达式梯度累加、广播的反向归约与方向导数交叉检查 | V1 已冻结待验 | [product](reviews/P14/product.md) |
| P15 | [逐格曝光单](https://github.com/juglanshutao-sudo/codex-random/tree/8113e6167c809dba848605f67b36c4e07bab119a/exposure-ledger--deda--p15) | D | 分层摄影表将保持格/换画/空格与原始图稿映射为离散帧 | V1 已冻结待验 | [visual](reviews/P15/visual.md) |
| P16 | [双泊松赛果台](https://github.com/juglanshutao-sudo/codex-random/tree/c35a2ef4c14cc5fcc3e02192b52296652d30336e/scoreline-workshop--deda--p16) | E | 两个进球数的有正则泊松对数线性模型，主场项和对手攻防拆解，留出概率评分及冷队回退 | V1 已冻结待验 | 待审 |

共有四个探索项目 P01—P04。需求驱动项目的公开依据与推断范围见各自 README 和设计材料。最终配额只计入完成独立复验且已核实交付的项目。

## 从哪里开始

- 想直接玩一局，打开归子俱乐部的网页，按棋盘点位移动，再从回放检查一手有多种合法骰序的局面。
- 想看作品，先看焦散光谱册，再聆听颗粒年鉴。两者都带可编辑配方和确定性渲染入口。
- 想检查可重复的研究，从双库补货前沿的翻相轨迹开始，看同一策略在长期平均与短期冲击下如何给出相反结果。

## 各项目的实物与可复核证据

| 槽位 | 值得尝试的操作 | 演示或实测 | 被审源码 |
|---|---|---|---|
| P01 | 给两次相同读数加一个缺口，查看在限定量程和变化速度下真正可能的总量。 | [打开](../../../slewbound-quadrature--deda--p01/evidence/demo.json) | [`bca22cd49d`](https://github.com/juglanshutao-sudo/codex-random/tree/bca22cd49d17c11ac9da0f1b8fe5354dbeb9eee3/slewbound-quadrature--deda--p01) |
| P02 | 调整词库重启间距，比较少存的字节和一次点查多读的键。 | [打开](../../../lexicon-restarts--deda--p02/evidence/study.csv) | [`947511109c`](https://github.com/juglanshutao-sudo/codex-random/tree/947511109cf39c7cd95158fb4f8197a02d410587/lexicon-restarts--deda--p02) |
| P03 | 在网格和居中星图间切换，观察带宽、下轮廓和乘法耗时何时朝相反方向变化。 | [打开](../../../mesh-order-budget--deda--p03/evidence/results.md) | [`78e55c17e3`](https://github.com/juglanshutao-sudo/codex-random/tree/78e55c17e387478303d97ecc6b2e18792e587339/mesh-order-budget--deda--p03) |
| P04 | 重放季节突变后的订单与积欠，观察总体平均值会掩盖的失败区间。 | [打开](../../../pipeline-frontier--deda--p04/evidence/study.png) | [`54feda50fd`](https://github.com/juglanshutao-sudo/codex-random/tree/54feda50fd6062c8706c337e0859d36c693d90c4/pipeline-frontier--deda--p04) |
| P05 | 拿那张能正常解码的条码样稿测静区，再看格内缺墨的位置。 | [打开](../../../quiet-stripes--deda--p05/samples/offcenter.png) | [`66d4789641`](https://github.com/juglanshutao-sudo/codex-random/tree/66d47896410d322ea7a57b52fdfa0e8aec74ce55/quiet-stripes--deda--p05) |
| P06 | 重开 150 分教学局，更正第三格，检查前一格红利和本格得分怎样一起改变。 | [打开](../../../tenth-frame--deda--p06/evidence/demo.txt) | [`30a95168b7`](https://github.com/juglanshutao-sudo/codex-random/tree/30a95168b7d5896f34635206f2c70477640a4b77/tenth-frame--deda--p06) |
| P07 | 两份 ODT 看起来缩进相同，逐层查明格式声明已从直接样式移回模板。 | [打开](../../../style-descent--deda--p07/evidence/compare.json) | [`55c8e4adfb`](https://github.com/juglanshutao-sudo/codex-random/tree/55c8e4adfbfb8352b5f230dff97cefd574aca023/style-descent--deda--p07) |
| P08 | 搬动一套带同名录音的小曲库，手工定案、保序导出，再逐首重开。 | [打开](../../../playlist-resettle--deda--p08/evidence/v1.txt) | [`80a30c9633`](https://github.com/juglanshutao-sudo/codex-random/tree/80a30c96339a04b9450b4370d83eb8a0c2c1ee07/playlist-resettle--deda--p08) |
| P09 | 掷骰安排脱子次序，同电脑完成一局，从回放查哪一步改变了残局。 | [打开](../../../bearoff-club--deda--p09/evidence/desktop.png) | [`778cb10ee3`](https://github.com/juglanshutao-sudo/codex-random/tree/778cb10ee3fd7aead532b04d8657fac7d8f039a2/bearoff-club--deda--p09) |
| P10 | 在有限词库里延长字头，分辨何时该继续、诈唬或要求对手举出证词。 | [打开](../../../prefix-parlor--deda--p10/README.md) | [`dd7fd502a6`](https://github.com/juglanshutao-sudo/codex-random/tree/dd7fd502a6d5d2ff0e555eae71d499cc428ffad8/prefix-parlor--deda--p10) |
| P11 | 对照同一音源的三章声景；打开事件表，把听到的一粒声音追溯到原声帧。 | [打开](../../../grain-almanac--deda--p11/album.m3u8) | [`ce31087e81`](https://github.com/juglanshutao-sudo/codex-random/tree/ce31087e812ff8116ff3cd7feef9f1ad199df930/grain-almanac--deda--p11) |
| P12 | 观看曲镜造成的焦散在一周摆动中变形，用同一配方重新印出图版。 | [打开](../../../catacaustic-folios--deda--p12/editions/02-suture.webp) | [`fd6820d91a`](https://github.com/juglanshutao-sudo/codex-random/tree/fd6820d91ae73c5e45a9fc500359567ad5bc0896/catacaustic-folios--deda--p12) |
| P13 | 从共享版本分开修改同一数组，把真正冲突的格子与可自动合并的修改分开。 | [打开](../../../branch-array--deda--p13/evidence/demo.jsonl) | [`bac4d2b7b6`](https://github.com/juglanshutao-sudo/codex-random/tree/bac4d2b7b655c1780925a8fc6e13d889d5220cb8/branch-array--deda--p13) |
| P14 | 沿计算图重放每条边的反向贡献，核对一个变量被重复使用时的梯度。 | [打开](../../../adjoint-tape--deda--p14/evidence/demo.txt) | [`f3dffd6cc5`](https://github.com/juglanshutao-sudo/codex-random/tree/f3dffd6cc51bc5d611ed09577fcb0ef300025fb1/adjoint-tape--deda--p14) |
| P15 | 只画几张素材，编辑分层摄影表控制每格曝光，逐帧核对导出。 | [打开](../../../exposure-ledger--deda--p15/README.md) | [`8113e6167c`](https://github.com/juglanshutao-sudo/codex-random/tree/8113e6167c809dba848605f67b36c4e07bab119a/exposure-ledger--deda--p15) |
| P16 | 用第一赛季拟合攻防，再逐场检查第二赛季的概率和新队回退。 | [打开](../../../scoreline-workshop--deda--p16/evidence/demo/report.json) | [`c35a2ef4c1`](https://github.com/juglanshutao-sudo/codex-random/tree/c35a2ef4c14cc5fcc3e02192b52296652d30336e/scoreline-workshop--deda--p16) |

## 团队与验收口径

每个槽位由同号负责人研发。P01—P04 的三项责任分别由 `/root/science_sources`、`/root/science_methods` 与 `/root/science_repro`承担。普通项目的评审者及角色写在各自独立报告内；截图先经独立观察，再核对实现与运行。共 7 个活跃槽位，按各角色实际返回依次派发。主控负责登记事务、冻结快照、复跑用户入口、公共索引和远端核对。
