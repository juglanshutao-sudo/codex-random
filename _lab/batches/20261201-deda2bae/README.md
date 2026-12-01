# 自主研发实验室 · 20261201-deda2bae

16 个登记槽位中，12 个已有冻结源码和实测证据，0 个通过最终独立复验。可从表中打开精确版本以复现。工作分支与默认分支的保存回执分别核对。

登记序号 577—592。首轮历史核查覆盖 63 个已有作品。宿主含主控共 7 个活跃槽位。详见[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/f31c429fc633674160a9f4155c25e642ca0b9a72/registry/20261201-deda2bae)、[环境记录](environment.md)、[候选筛选](selection.md)和[逐项目版本](versions.json)。

| 槽位 | 项目及源码 | 类别 | 核心机制 | 研发状态 | 独立审查 |
|---|---|---|---|---|---|
| P01 | [遥测积分边界](https://github.com/juglanshutao-sudo/codex-random/tree/bca22cd49d17c11ac9da0f1b8fe5354dbeb9eee3/slewbound-quadrature--deda--p01) | F | 积分相交的分段线性 Lipschitz 上下包络，量化缺测与抖动 | V1 已冻结待验 | [methods](reviews/P01/methods.md) · [repro](reviews/P01/repro.md) · [sources](reviews/P01/sources.md) |
| P02 | [词库重启间距实验](https://github.com/juglanshutao-sudo/codex-random/tree/2fc75bfb49c00a89fead1aeba49bdf60d377abff/lexicon-restarts--deda--p02) | G | 字节串前缀差分、周期独立重启点二分加顺序解码；对照无压缩有序块及逐词检索预言机 | V1 已冻结待验 | [methods](reviews/P02/methods.md) · [repro](reviews/P02/repro.md) · [sources](reviews/P02/sources.md) |
| P03 | [网格重排账本](https://github.com/juglanshutao-sudo/codex-random/tree/08c59dc8ac931df815b3ba396a6ce5bfbf0a56ce/mesh-order-budget--deda--p03) | F | 逆 Cuthill–McKee 与原序及度排序，计半带宽、profile和预处理摊销 | V1 已冻结待验 | [methods](reviews/P03/methods.md) · [repro](reviews/P03/repro.md) · [sources](reviews/P03/sources.md) |
| P04 | [双库补货前沿](https://github.com/juglanshutao-sudo/codex-random/tree/54feda50fd6062c8706c337e0859d36c693d90c4/pipeline-frontier--deda--p04) | F | 显式双运输管线、旧欠单优先、共同需求轨迹配对政策 | V3 已冻结待验 | [methods](reviews/P04/methods.md) · [repro](reviews/P04/repro.md) · [sources](reviews/P04/sources.md) |
| P05 | [条纹留白尺](https://github.com/juglanshutao-sudo/codex-random/tree/66d47896410d322ea7a57b52fdfa0e8aec74ce55/quiet-stripes--deda--p05) | C | 跨扫描行灰阶二值化、护栏和奇偶校验反解13位编码、按模组计静区与分歧 | V3 已冻结待验 | [product](reviews/P05/product.md) |
| P06 | [第十格记分簿](https://github.com/juglanshutao-sudo/codex-random/tree/30a95168b7d5896f34635206f2c70477640a4b77/tenth-frame--deda--p06) | C | 按球架组与第十格补球状态机记账，维护未结奖励对后续投球的依赖 | V1 已冻结待验 | [product](reviews/P06/product.md) |
| P07 | [样式继承检视器](https://github.com/juglanshutao-sudo/codex-random/tree/55c8e4adfbfb8352b5f230dff97cefd574aca023/style-descent--deda--p07) | D | 解析 ODF 段落样式族、样式继承和自动样式覆盖，保留来源链并检测循环与悬空引用 | V1 已冻结待验 | 待审 |
| P08 | [歌单迁移簿](https://github.com/juglanshutao-sudo/codex-random/tree/80a30c96339a04b9450b4370d83eb8a0c2c1ee07/playlist-resettle--deda--p08) | C | 保序路径后缀层次匹配、人工歧义解决、安全相对路径与重新读取验证 | V1 已冻结待验 | 待审 |
| P09 | [归子俱乐部](https://github.com/juglanshutao-sudo/codex-random/tree/778cb10ee3fd7aead532b04d8657fac7d8f039a2/bearoff-club--deda--p09) | B | 不同骰序的合法走法枚举、必须尽用点数与高骰优先、超点脱子和双骰四步、先脱尽胜 | V1 已冻结待验 | [visual](reviews/P09/visual.md) |
| P10 | 半词客厅 | B | 不完整公开词片段的挑战/举证、最短成词约束、可核查词典树策略和多局结算 | 负责人已接单，研发中 | 待审 |
| P11 | [颗粒年鉴](https://github.com/juglanshutao-sudo/codex-random/tree/ce31087e812ff8116ff3cd7feef9f1ad199df930/grain-almanac--deda--p11) | A | 种子化颗粒调度、重叠加窗、立体声声像与包络 | V1 已冻结待验 | 待审 |
| P12 | [焦散光谱册](https://github.com/juglanshutao-sudo/codex-random/tree/fd6820d91ae73c5e45a9fc500359567ad5bc0896/catacaustic-folios--deda--p12) | A | 参数曲线法线反射、相邻光线求交和有限曝光积累 | V1 已冻结待验 | 待审 |
| P13 | [分枝数组档案](https://github.com/juglanshutao-sudo/codex-random/tree/bac4d2b7b655c1780925a8fc6e13d889d5220cb8/branch-array--deda--p13) | G | 持久化树路径复制、利用子树共享剪枝、三方合并输出冲突区间 | V1 已冻结待验 | 待审 |
| P14 | 伴随磁带 | G | 小型反向模式自动微分磁带、共享子表达式梯度累加、广播的反向归约与方向导数交叉检查 | 负责人已接单，研发中 | 待审 |
| P15 | 逐格曝光单 | D | 分层摄影表将保持格/换画/空格与原始图稿映射为离散帧 | 负责人已接单，研发中 | 待审 |
| P16 | 双泊松赛果台 | E | 两个进球数的有正则泊松对数线性模型，主场项和对手攻防拆解，留出概率评分及冷队回退 | 负责人已接单，研发中 | 待审 |

共有四个探索项目 P01—P04。需求驱动项目的公开依据与推断范围见各自 README 和设计材料。最终配额只计入完成独立复验且已核实交付的项目。
