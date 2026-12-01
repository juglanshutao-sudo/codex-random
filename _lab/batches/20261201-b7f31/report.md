# 自主研发批次 20261201-b7f31

[共同登记 337–352](https://github.com/juglanshutao-sudo/codex-random/commit/504f6be0cef2ab9586b8ae78f6f84a544d4d92d2) · [候选及历史比较](discovery.md) · [立项机制](selected.json) · [独立评审](reviews/) · [独立解包复测](verification/)

运行环境为 Linux x86-64。主智能体 /root 负责共同登记、集成和复验。宿主提供主控以外 6 个席位。每一槽位由同名 p01–p16 中相应的独立任务负责。首轮研究审查采用错位交叉分工，作者从另外三个研究项目的负责人处分别取得文献、方法和独立复现意见。详情见对应报告。

| 项目 / 类别 | 机制及体验 | 开发状态 | 固定源码 | 审查与证据 |
| --- | --- | --- | --- | --- |
| [P01 turnstile-orbits](../../../turnstile-orbits--b7f31--p01/) · F | 精确枚举整系数猫映射的周期轨道，对照粗粒度熵随时间的上升与回归，改变网格因子 | 深化待独立复验 | [`39a93310`](https://github.com/juglanshutao-sudo/codex-random/tree/39a93310c9931ed47b3739dedb0e078614a28193/turnstile-orbits--b7f31--p01) | [p02](reviews/P01-p02.md), [p03](reviews/P01-p03.md), [p04](reviews/P01-p04.md) · [证据](../../../turnstile-orbits--b7f31--p01/evidence/) |
| [P02 coupon-cabinet](../../../coupon-cabinet--b7f31--p02/) · F | 对非均匀有限卡组作子集动态规划求集齐时间分布，与均匀近似及模拟比对 | V1 已冻结，审查处理中 | [`31504c26`](https://github.com/juglanshutao-sudo/codex-random/tree/31504c26de82dcd5c164aa6dd0a00b7a1c43f930/coupon-cabinet--b7f31--p02) | [p01](reviews/P02-p01.md), [p03](reviews/P02-p03.md), [p04](reviews/P02-p04.md) · [证据](../../../coupon-cabinet--b7f31--p02/evidence/) |
| [P03 prefix-trial](../../../prefix-trial--b7f31--p03/) · G | 比较普通 trie 与压缩 radix trie 的字符比较、节点数与查找行为，控制共享前缀与负查询 | V1 已冻结，审查处理中 | [`9434bc58`](https://github.com/juglanshutao-sudo/codex-random/tree/9434bc58186c46b5dd7ef132d5ab63c4e262b481/prefix-trial--b7f31--p03) | [p01](reviews/P03-p01.md), [p02](reviews/P03-p02.md), [p04](reviews/P03-p04.md) · [证据](../../../prefix-trial--b7f31--p03/evidence/) |
| [P04 ballot-belt](../../../ballot-belt--b7f31--p04/) · F | 用超几何实际覆盖率对照二项式近似的单侧验收抽样计划，穷举有限总体 | V1 已冻结，审查处理中 | [`3b1b9bfb`](https://github.com/juglanshutao-sudo/codex-random/tree/3b1b9bfb2e1c490f4cd070ca8fd43b9dd32addfa/ballot-belt--b7f31--p04) | [p01](reviews/P04-p01.md), [p02](reviews/P04-p02.md), [p03](reviews/P04-p03.md) · [证据](../../../ballot-belt--b7f31--p04/evidence/) |
| [P05 tariff-freeze](../../../tariff-freeze--b7f31--p05/) · C | 只读解析 tar 成员并按路径配对区分载荷、顺序、所有者、模式和时间差异，处理重复名 | V1 已冻结，审查处理中 | [`644f0acc`](https://github.com/juglanshutao-sudo/codex-random/tree/644f0accbf2ec759fca25bae64c1b60b60aec835/tariff-freeze--b7f31--p05) | [p06](reviews/P05-p06.md) · [证据](../../../tariff-freeze--b7f31--p05/evidence/) |
| [P06 gedcom-kin](../../../gedcom-kin--b7f31--p06/) · C | 把 GEDCOM INDI/FAM 双向声明汇成带来源行的家族关联图，查悬空、单边和祖先环 | 研发及独立复验通过 | [`8c1f0980`](https://github.com/juglanshutao-sudo/codex-random/tree/8c1f09802416cf743e844a66bb48fe444efce5ee/gedcom-kin--b7f31--p06) | [root](reviews/P06-root.md) · [证据](../../../gedcom-kin--b7f31--p06/evidence/) |
| [P07 calendar-patch](../../../calendar-patch--b7f31--p07/) · C | 按 RSS GUID 与 enclosure 双重身份关联两版 feed，保守隔离身份歧义和重复 | V1 已冻结，审查处理中 | [`a78be0b6`](https://github.com/juglanshutao-sudo/codex-random/tree/a78be0b6f807ffa3dd28c44e123a2bdb95843d57/calendar-patch--b7f31--p07) | [root](reviews/P07-root.md) · [证据](../../../calendar-patch--b7f31--p07/evidence/) |
| [P08 opus-milepost](../../../opus-milepost--b7f31--p08/) · C | 按逻辑流组装跨页包，解释 OpusHead pre-skip 和末页 granule 以导出逐链可听样本数 | V1 已冻结，审查处理中 | [`11c0491e`](https://github.com/juglanshutao-sudo/codex-random/tree/11c0491e6aff00a9d2882f132c33bbd5296c00f5/opus-milepost--b7f31--p08) | [root](reviews/P08-root.md) · [证据](../../../opus-milepost--b7f31--p08/evidence/) |
| P09 amber-vault · B | 令封存区按邻接规则不断结晶，在有限行动中移运易碎琥珀，逐关结算并可重玩 | 已登记 | — | — |
| P10 verse-wheel · A | 用短语间语义状态转移及长距离回指编排多段连续散文，同种子生成可印版本 | 已登记 | — | — |
| P11 screen-rake · D | 把局部曝光转换为有界连续笔画，按角度组交叉排线并导出绘图机矢量路径 | 已登记 | — | — |
| P12 turtle-stack · G | 解释受限二维图形语言的矩阵级联和局部 push/pop，生成路径与逐指令变换来源可重播 | 已登记 | — | — |
| P13 necklace-lex · G | Lyndon 分解、最小循环移位与原根周期协同生成可重读的项链类规范证书 | 已登记 | — | — |
| P14 loam-lottery · B | 地块前茬改变收益和地力，预报下选择作物和储粮，有限季节胜负与重放 | 已登记 | — | — |
| P15 phoneme-post · E | 从配对样本学习可变长度字母音素对齐与带权候选，输出不确定性与留出评估 | 已登记 | — | — |
| P16 gear-almanac · G | 编译模同余约束，广义 CRT 组合非互素周期间隔并解释冲突与窗口计数 | 已登记 | — | — |

项目说明内含运行入口、依赖与范围。源码版本列指向固定提交，各项目评审报告记录实际受审版本。最终保存情况以远端交付回执为准。
