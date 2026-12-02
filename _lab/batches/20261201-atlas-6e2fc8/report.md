# Atlas · 16 项作品与独立验收

原批次 `20261201-atlas-6e2fc8` 的 16 个槽位均通过研发验收，其中 4 项为探索研究，7 项可追溯到公开的使用流程。认领序号为 815–830。各行的项目名进入源码与使用说明，另列给读者直接打开的成品和对应复验。

## 从三件作品开始

- 想直接玩，可下载「翻盘夜班」，按项目首页启动，在一叠有正反面的煎饼里找最快的连翻路线。打出的小票还可以复盘和独立验算。
- 想看作品如何制成，可先听「玻璃港三景」的第二轨，再改变一个音符的水位，把新录音和分谱对照。
- 想亲手推翻一个直觉，可打开「席位悖论图谱」。三个地区的总席位从 3 增到 4，其中最小的地区反而丢席。

## 逐项交付

| 槽位、项目与源码 | 类别 | 核心机制 | 验收结果与实测 | 成品、证据与审查 |
| --- | --- | --- | --- | --- |
| P01 [抽检停表](../../../lot-curtail--6e2fc8--p01/) | 工程与科研 | 无放回超几何路径概率递推与穷举决策等价证书 | 通过。逐路径核对 75,768 次抽检决定，并穷举 144 组双批次工时分布。40 件中有 6 件次品的例子平均少检 12.79%；有序批次会改变接收概率。 | [体验](../../../lot-curtail--6e2fc8--p01/preview.svg) · [实测](../../../lot-curtail--6e2fc8--p01/results/v3-shift.json) · [独立审查](../../../lot-curtail--6e2fc8--p01/REVIEW.md) |
| P02 [缺货透镜](../../../stockout-lens--6e2fc8--p02/) | 工程与科研 | 离散删失 Kaplan–Meier 风险集、分位数可识别性与配对库存损失 | 通过。独立配额、192 天训练的 32 组配对实验中有 31 组降低损失，平均每天降低 2.860。库存与需求相关时优势可逆转。含糊订单给出可识别范围，并通过发布中断恢复测试。 | [体验](../../../stockout-lens--6e2fc8--p02/evidence/summary.csv) · [实测](../../../stockout-lens--6e2fc8--p02/evidence/v3-tests.txt) · [独立审查](../../../stockout-lens--6e2fc8--p02/REVIEW.md) |
| P03 [端点勘测](../../../runge-scope--6e2fc8--p03/) | 工程与科研 | Floater–Hormann 有理重心插值与全局多项式、线性基线 | 通过。对照三类插值法并保存误差峰值坐标。用精确有理数复核高阶计算，见证点相对误差从 5.66×10⁻⁵ 降至 6.11×10⁻¹⁷；细化网格找回有限采样漏过的尖峰。 | [体验](../../../runge-scope--6e2fc8--p03/preview.png) · [实测](../../../runge-scope--6e2fc8--p03/evidence/review-cases.json) · [独立审查](../../../runge-scope--6e2fc8--p03/REVIEW.md) |
| P04 [席位悖论图谱](../../../seat-paradox--6e2fc8--p04/) | 工程与科研 | 原始人口格点枚举、精确商数比较与无平票筛选 | 通过。枚举 82,920 个扩席步。在给定范围内，人口 (1,3,3) 从 3 席扩到 4 席时最小地区失去一席。平票路径和按人口分层的反例均可复算。 | [体验](../../../seat-paradox--6e2fc8--p04/evidence/v3-tie-atlas.json) · [实测](../../../seat-paradox--6e2fc8--p04/evidence/v3-tie-atlas.json) · [独立审查](../../../seat-paradox--6e2fc8--p04/REVIEW.md) |
| P05 [跨版读报](../../../column-relay--6e2fc8--p05/) | 实用独立软件 | METS 逻辑树到分页面 ALTO 引用解析及逐段来源 | 通过。以 1814 年报纸的 METS/ALTO 原件复原跨页栏序与断词。终验另选文章，逐一对照 6 个区域、248 行和 27 对原文定位。 | [体验](../../../column-relay--6e2fc8--p05/evidence/ferry/reading.txt) · [实测](../../../column-relay--6e2fc8--p05/evidence/ferry/reading.txt) · [独立审查](../../../column-relay--6e2fc8--p05/REVIEW.md) |
| P06 [语料移轴](../../../tier-splice--6e2fc8--p06/) | 实用独立软件 | 时间槽重映射与从属标注引用闭包 | 通过。8 组离线回归及真实 EAF 与官方 XSD 核对通过。终验含空剪辑、重复头部备注和所选标注层的祖先闭包。 | [体验](../../../tier-splice--6e2fc8--p06/evidence/example/merged.eaf) · [实测](../../../tier-splice--6e2fc8--p06/evidence/v3-checks.txt) · [独立审查](../../../tier-splice--6e2fc8--p06/REVIEW.md) |
| P07 [渐变迁印](../../../ramp-porter--6e2fc8--p07/) | 创作工具 | 解释分段中点、曲线与 HSV 路径，自适应细分为 SVG 色标并评估导出误差 | 通过。扫描 70 个 GIMP 渐变预设，其中 64 个可转换，6 个退化中点按接口拒绝。用 GIMP 与 Inkscape 原生渲染核对灰色过渡、动态端点与透明硬边。 | [体验](../../../ramp-porter--6e2fc8--p07/evidence/proof-quayside.png) · [实测](../../../ramp-porter--6e2fc8--p07/evidence/proof-quayside.png) · [独立审查](../../../ramp-porter--6e2fc8--p07/REVIEW.md) |
| P08 [声档台账](../../../bext-ledger--6e2fc8--p08/) | 实用独立软件 | RIFF 块流式解析、BEXT 身份匹配与 PCM 独立摘要 | 通过。读取 BWF MetaEdit CORE 与公开 FADGI 音档，核验超过 4 GiB 的 RF64 PCM 摘要；空字段、原位读取失败及交付缺件分别定位。 | [体验](../../../bext-ledger--6e2fc8--p08/examples/receipt.json) · [实测](../../../bext-ledger--6e2fc8--p08/evidence/rf64-large.json) · [独立审查](../../../bext-ledger--6e2fc8--p08/REVIEW.md) |
| P09 [浴场熄灯以后](../../../lido-shutter--6e2fc8--p09/) | 视觉与交互作品 | 列交织、物理节距与遮罩相位复原 | 通过。三幅原创四相栅片动画可在浏览器操作。数字印版检查比对 1,497,600 个可见 RGB 像素，打印文件含四张 A4 和缩放校准尺。 | [体验](../../../lido-shutter--6e2fc8--p09/index.html) · [实测](../../../lido-shutter--6e2fc8--p09/print/after-the-lido.pdf) · [独立审查](../../../lido-shutter--6e2fc8--p09/REVIEW.md) |
| P10 [玻璃港三景](../../../glass-harbor--6e2fc8--p10/) | 视觉与交互作品 | 由摩擦包络、非整数模态和可调失谐生成三个相连场景 | 通过。三首原创曲目共 117 秒。改变谱中水位会移动目标音高；分声部复混与原片段相差至多 1 个 PCM 单位，节目缩短和进程中断后的再发行均经验证。 | [体验](../../../glass-harbor--6e2fc8--p10/release/02-chain-ferry.wav) · [实测](../../../glass-harbor--6e2fc8--p10/evidence/verification.txt) · [独立审查](../../../glass-harbor--6e2fc8--p10/REVIEW.md) |
| P11 [翻盘夜班](../../../flip-service--6e2fc8--p11/) | 完整游戏 | 带符号排列的前缀翻转与精确最短路、逐单挑战和回放 | 通过。独立穷举 50,352 个状态和 1,673 条低阶可玩边。Chromium 实玩七关及复盘，320、390 像素视口实点六盘；下载的出餐票可独立验算。 | [体验](../../../flip-service--6e2fc8--p11/index.html) · [实测](../../../flip-service--6e2fc8--p11/evidence/oracle.txt) · [独立审查](../../../flip-service--6e2fc8--p11/REVIEW.md) |
| P12 [空房间的两份清单](../../../room-inventory--6e2fc8--p12/) | 创作工具 | 标记槽位的循环词库置换与受保护字面量 | 通过。实读单页 A4 双联，验证改稿、重新开稿、带坐标的保护行校勘和 51 次有符号位移还原。另将改稿排成两页并检查标点禁则。 | [体验](../../../room-inventory--6e2fc8--p12/edition/diptych.pdf) · [实测](../../../room-inventory--6e2fc8--p12/evidence/checks.txt) · [独立审查](../../../room-inventory--6e2fc8--p12/REVIEW.md) |
| P13 [区间码印机](../../../interval-press--6e2fc8--p13/) | 基础系统 | 固定精度 E1/E2/E3、累积频数、有限终止和码本封装 | 通过。压缩后逐字节解包，独立核验 324 个符号边界。另取 273 字节序列的两个窗口，逐项对照 196 次解码读位并验证残缺输入保存原输出。 | [体验](../../../interval-press--6e2fc8--p13/examples/ticket-decoder.jsonl) · [实测](../../../interval-press--6e2fc8--p13/evidence/measure.tsv) · [独立审查](../../../interval-press--6e2fc8--p13/REVIEW.md) |
| P14 [枝谱版画机](../../../sprig-grammar--6e2fc8--p14/) | 创作工具 | 加权递归形状文法、仿射组合与有界展开 | 通过。三份原创文法、六张彩样，附《窑字》分色版。独立重合成种子 41 的 435,712 个像素，全色像素均相同，最大通道误差 1/255。 | [体验](../../../sprig-grammar--6e2fc8--p14/prints/proof.jpg) · [实测](../../../sprig-grammar--6e2fc8--p14/prints/kiln/edition.json) · [独立审查](../../../sprig-grammar--6e2fc8--p14/REVIEW.md) |
| P15 [余数铸局](../../../residue-mint--6e2fc8--p15/) | 基础系统 | 余数图最短路求 Apéry 集、前驱证书与缺口计数 | 通过。对面额 6、9、20 得最大缺口 43、缺口总数 22。独立直接枚举核对余数门槛、区间和逆序号，并验算第 10⁸⁰+4 个缺口。 | [体验](../../../residue-mint--6e2fc8--p15/examples/parcels.json) · [实测](../../../residue-mint--6e2fc8--p15/evidence/v3.txt) · [独立审查](../../../residue-mint--6e2fc8--p15/REVIEW.md) |
| P16 [重建账簿](../../../rebuild-trace--6e2fc8--p16/) | 基础系统 | 声明式 DAG、规则和内容散列、失败后的状态提交 | 通过。损坏未选目标后更新另一目标，事务拒绝发布、原指针保留；全量重建恢复。独立解包核验、重建 14 项成员的源码 ZIP，逐字节相同。 | [体验](../../../rebuild-trace--6e2fc8--p16/evidence/rebuild-trace-source.zip) · [实测](../../../rebuild-trace--6e2fc8--p16/evidence/rebuild-trace-source.zip) · [独立审查](../../../rebuild-trace--6e2fc8--p16/REVIEW.md) |

## 运行环境、版本与复验

项目由 16 个原负责人分波承担，原工作区和目录均沿用。环境为 Codex Cloud / Linux x86-64、CPython 3.12.14，按作品使用 Chromium、GIMP、Inkscape、FFmpeg、Poppler 和 SciPy 等工具。并发上限为主智能体和 6 名子智能体，历史与选题调查、项目研发和独立评审分别派发。[原立项与负责人](charter.json) · [启动时的历史核查](history-snapshot.json)

四个研究项目分设已有工作、方法实现、复现与反例三项独立责任。P01、P04 的后续代码由批次主智能体参与，独立结论来自其他评审者。P03 后续负责人接手原作者已完成的数值实验，补齐使用说明并锁定源码指纹。普通项目由未参与各作品开发的评审者经真实使用后验收。各项目的 REVIEW.md 列受验提交及具体评审记录。[文献与边界](reviews/literature.md) · [方法初审](reviews/methods.md) · [方法复核](reviews/methods-final.md) · [复现初审](reviews/reproduction.md) · [最终反例验证](reviews/reproduction-final.md)

汇总回执包含 16 个槽位的 35 条实际命令及其退出状态和末段输出。原有通过记录沿用，恢复阶段只补 P03、P06、P14、P16；两项浏览器项目使用本地 HTTP 的成功复验结果。需要复验单项时，在仓库根目录执行下列命令，把 P03 换成相应槽位。[命令回执](checks.json) · [批次运行器](run_checks.py)

```sh
python3 -B _lab/batches/20261201-atlas-6e2fc8/run_checks.py --slots P03
python3 -B _lab/batches/20261201-atlas-6e2fc8/verify_delivery.py
```

独立检查还覆盖公开的历史报刊、上游语料文件、原生图像渲染、可交互浏览器、PDF 文本、音轨解码与文件损坏后的恢复。[实用工具复核](reviews/practical-acceptance.md) · [艺术与游戏复核](reviews/art-acceptance.md) · [编码、版画、数值与构建复核](reviews/systems-acceptance.md)

## 需求依据和验证边界

以下七项有文献、格式互操作样例、创作教程或实际的工作流记录。每份材料说明了公开来源直接支持的操作、项目作者所作推断和本机重演结果。
- P05 [跨版读报](../../../column-relay--6e2fc8--p05/docs/sources.md)
- P06 [语料移轴](../../../tier-splice--6e2fc8--p06/docs/design.md)
- P07 [渐变迁印](../../../ramp-porter--6e2fc8--p07/README.md)
- P08 [声档台账](../../../bext-ledger--6e2fc8--p08/SOURCES.md)
- P12 [空房间的两份清单](../../../room-inventory--6e2fc8--p12/evidence/references.md)
- P14 [枝谱版画机](../../../sprig-grammar--6e2fc8--p14/STUDIO.md)
- P16 [重建账簿](../../../rebuild-trace--6e2fc8--p16/evidence/development.md)

P09、P12、P14 的印刷验证覆盖数字印版和实际渲染，物理纸样、透明片和印刷机未实测。P10 通过解码、声部重混及频谱检查，独立评审未做主观听音或真实玻璃杯测量。P11 的手机验证使用 Chromium 触控模拟。四个研究项目各自限定了采样、实验网格或抽样模型，单项的反例、否定结果和适用条件保留在项目首页与独立报告中。

原批次工作分支为 [lab/20261201-atlas-6e2fc8](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-atlas-6e2fc8)。本表可在默认分支按项目目录追溯；完成登记保存实际整合提交和每个目录的树对象。[原 16 槽登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-atlas-6e2fc8) · [全库分类索引](../../catalog/README.md)
