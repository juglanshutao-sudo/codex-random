# 批次 20261203-28a1b902efaa 交付报告

16 项均已通过独立终审。四项探索研发分别由三名独立评审负责问题与文献、方法与实现、复现与反例。六项实用软件均有可核查的需求依据，来自考古发掘报告、水文测量手册、连续出版物编目规范、渔业读龄资料、古地磁数据工作流和击剑赛事记录。每个项目的立项书列出至少三个参照与本作的差异。

[逐项运行命令、作品与演示](SHOWCASE.md) · [立项、选题冲突与备选](selection.md) · [共享登记目录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261203-28a1b902efaa)

## 从作品开始

- **想玩**可以先开「十二只杯子的冲刺」，用桌面键盘或屏幕操作区跑一次，再从掉杯处重练。[游戏说明](../../../cupyard-sprint--28a1--p09/README.md)
- **想读或动手做**可以先开「船台留声」，换动任意一行，抄下票上的六位页码即可重读。纸本附四张可打印书叶。[读本说明](../../../slipway-verses--28a1--p12/README.md) · [A4 裁装 PDF](../../../slipway-verses--28a1--p12/samples/cut-leaves.pdf)
- **想听**可以先播放「三线相会」的五段示例，听同一主题号的会合和不同主题的偶然齐奏。[WAV 对比音频](../../../meeting-beat--28a1--p15/demo/atlas/comparison.wav)
- **想复现实验**可以从公平位的 17 面骰开始。输入相同位串，比较两种方法的耗位、逾时与精确均值。[实验与命令](../../../recycled-die--28a1--p02/README.md)

## 作品、实测与被审版本

项目名通向完整源码和 README。最后两列可查看独立评审怎样复测，以及复测所用的代码。每项均附 V0 核心风险、V1 端到端实现、V2 审查修正与 V3 深化的记录。

| 槽位 | 类别与作品 | 机制与实测结果 | 独立复验 | 被审代码 |
| --- | --- | --- | --- | --- |
| P01 | 探索 · [交错级数的加速分界](../../../euler-crossover--28a1--p01/) | 给普通交错和与 Euler 变换的误差作有理数包围。在对数族 q=11/20 时，第 10 项才首次换向。第三种加速递推还与论文的显式权重逐项相符。 | [通过](../../../euler-crossover--28a1--p01/REVIEW.md) | [e06f469f6](https://github.com/juglanshutao-sudo/codex-random/commit/e06f469f66b64b6fc86747a565d83182c7b6b6f4) |
| P02 | 探索 · [公平位能省几次抛掷](../../../recycled-die--28a1--p02/) | 把未用完的随机位回收。17 面等概率骰的精确期望耗位从 160/17 降为 98/17；要让超时率低于 1%，两法分别需要 35 位和 8 位。 | [通过](../../../recycled-die--28a1--p02/REVIEW.md) | [e06f469f6](https://github.com/juglanshutao-sudo/codex-random/commit/e06f469f66b64b6fc86747a565d83182c7b6b6f4) |
| P03 | 探索 · [两件量块先量哪一件](../../../drift-weighing-order--28a1--p03/) | 从读数时刻预测量块 A−B 所含的漂移。固定步距与固定整段时长时，同一换件延迟产生不同的偏差，一组独立参数下四种排程与两种时基的八个结果均与逐次回放一致。 | [通过](../../../drift-weighing-order--28a1--p03/REVIEW.md) | [e06f469f6](https://github.com/juglanshutao-sudo/codex-random/commit/e06f469f66b64b6fc86747a565d83182c7b6b6f4) |
| P04 | 探索 · [分母封顶的单位分数](../../../unit-fraction-cap--28a1--p04/) | 穷举有上限的互异单位分数并核对贪心。27,924 个条件可复算。把上限从 23 提到 24，五个原有目标的贪心失败消失。 | [通过](../../../unit-fraction-cap--28a1--p04/REVIEW.md) | [e06f469f6](https://github.com/juglanshutao-sudo/codex-random/commit/e06f469f66b64b6fc86747a565d83182c7b6b6f4) |
| P05 | 实用软件 · [口沿份额簿 · Rim Account](../../../rim-account--28a1--p05/) | 从考古报告逐笔录入陶片，区分测得口沿比例与未记观测。六条原表记录共 16 片、42 克、0.11 EVE，五组导出的 35 个文件逐字节复现。 | [通过](../../../rim-account--28a1--p05/REVIEW.md) | [6f7f1e1fc](https://github.com/juglanshutao-sudo/codex-random/commit/6f7f1e1fcfd06ab64769fb70bb71545a382e64b9) |
| P06 | 实用软件 · [河宽测流簿 · Current Verticals](../../../current-verticals--28a1--p06/) | 逐垂线重建美国地质调查局 Red Creek 纸表。34 英尺处贡献最大流量份额 6.5042%，40 英尺处的纸表舍入差最大，可直接回查两行。 | [通过](../../../current-verticals--28a1--p06/REVIEW.md) | [6f7f1e1fc](https://github.com/juglanshutao-sudo/codex-random/commit/6f7f1e1fcfd06ab64769fb70bb71545a382e64b9) |
| P07 | 实用软件 · [期刊卷期馆藏单 · Serial Runs](../../../serial-runs--28a1--p07/) | 解析 MARC 853/863/866 记录，分别显示未出版、馆缺及记录矛盾。22 项测试通过，公开规范实例的文本和 CSV 均复现。 | [通过](../../../serial-runs--28a1--p07/REVIEW.md) | [b8b398783](https://github.com/juglanshutao-sudo/codex-random/commit/b8b398783c95178b73df86ac418d54c9f5c891ec) |
| P08 | 实用软件 · [鱼龄比例换算簿 · Catch Age Key](../../../catch-age-key--28a1--p08/) | 用按体长分档的读龄键推估渔获年龄比例。403 尾全表与 72 尾子样的对照中，八个体长档全覆盖仍漏掉五龄组；总变差为 239/4030。 | [通过](../../../catch-age-key--28a1--p08/REVIEW.md) | [366c02388](https://github.com/juglanshutao-sudo/codex-random/commit/366c02388968d747db0f9d2b188e2ebea8c6f545) |
| P09 | 游戏 · [十二只杯子的冲刺 · Cupyard Sprint](../../../cupyard-sprint--28a1--p09/) | 双手分工完成 3–6–3 叠杯。掉杯可跳回当步重练，再回放原回合。规则测试走过 350 个合法或非法操作前缀，Chromium 另行实测计时、恢复与回放。 | [通过](../../../cupyard-sprint--28a1--p09/REVIEW.md) | [3b95cb3b7](https://github.com/juglanshutao-sudo/codex-random/commit/3b95cb3b7589c1d5c9e09c0a2e9f9b6d171d0a8f) |
| P10 | 实用软件 · [地层倾斜还原簿 · Bedding Untilt](../../../bedding-untilt--28a1--p10/) | 把标本方向从地理坐标转到地层坐标，可追溯样品与标本层级。80 组 PmagPy 对照通过，六站共 42 条标本记录独立重算吻合。 | [通过](../../../bedding-untilt--28a1--p10/REVIEW.md) | [901991489](https://github.com/juglanshutao-sudo/codex-random/commit/901991489210c2196e2d7d29ef70039a520793ee) |
| P11 | 实用软件 · [击剑小组赛签表复核 · Poule Proof](../../../poule-proof--28a1--p11/) | 按逐场得分编击剑小组排名，识别抄反的比分、并列和待抽签席次。用布达佩斯世界杯 21 场核对，冲突输入会暂缓正式排位。 | [通过](../../../poule-proof--28a1--p11/REVIEW.md) | [6a6e89f23](https://github.com/juglanshutao-sudo/codex-random/commit/6a6e89f235d0c7ad3c47b12b8291a6d91cd6c853) |
| P12 | 交互作品 · [船台留声 · Slipway Verses](../../../slipway-verses--28a1--p12/) | 逐行翻动 24 句原创船台诗，以六位页码分享 4,096 种读本。完成 49,152 次翻动校验，双 PDF 渲染器核过四张 A4 书叶。 | [通过](../../../slipway-verses--28a1--p12/REVIEW.md) | [b9c177801](https://github.com/juglanshutao-sudo/codex-random/commit/b9c1778014099cbd2e3b2497c390b6ecd6e5e6bf) |
| P13 | 基础系统 · [谁有资格留下 · 有向论证图的三种外延](../../../defence-extension--28a1--p13/) | 改变论证图的一条反驳，比较三种外延语义并给证书。81 点实例由 2⁴⁰ 个稳定外延变成零，仅重算一个分量；24 次 ASPARTIX 对照全部吻合。 | [通过](../../../defence-extension--28a1--p13/REVIEW.md) | [366c02388](https://github.com/juglanshutao-sudo/codex-random/commit/366c02388968d747db0f9d2b188e2ebea8c6f545) |
| P14 | 基础系统 · [哪个控制点不能省 · 可变字形的稀疏位移](../../../contour-delta--28a1--p14/) | 反推可变字体轮廓必须保留哪些控制点。真实 Roboto Mono 的 H 有两套互不相交的六点最优解；4,096 个候选子集穷举与独立字体引擎对照可复现。 | [通过](../../../contour-delta--28a1--p14/REVIEW.md) | [7c436e80a](https://github.com/juglanshutao-sudo/codex-random/commit/7c436e80aae7ba2f32396b3665d75487a0a76359) |
| P15 | 创作工具 · [三线相会 · 给速度卡农指定碰面的那一拍](../../../meeting-beat--28a1--p15/) | 指定三个速度不同的声部在哪个音会合，解出入场时刻并导出分轨和谱。含五段共 11.5 秒的对比音频，起音时刻和分轨合成均可校核。 | [通过](../../../meeting-beat--28a1--p15/REVIEW.md) | [49b3a3880](https://github.com/juglanshutao-sudo/codex-random/commit/49b3a3880003e6904a6da04f57cb3d4e705310dc) |
| P16 | 基础系统 · [一剪值半步 · 红蓝 Hackenbush 的接地局值](../../../ground-cut--28a1--p16/) | 剪开红蓝 Hackenbush 的边，查看脱地连枝、精确局值及先后手胜负。独立证书程序复核 19,117 次局面计算，并对照文献四茎例。 | [通过](../../../ground-cut--28a1--p16/REVIEW.md) | [b8b398783](https://github.com/juglanshutao-sudo/codex-random/commit/b8b398783c95178b73df86ac418d54c9f5c891ec) |

## 执行、审查与交付

采用说明书 4.1 的 create_batch 模式。主智能体单写本批登记、分支与公共索引。首次登记获远端接纳的提交为 c4d1df9，16 个事件序号为 1784–1799。每项有独立项目目录与负责人，16 名负责人按波次工作，同时运行的智能体上限为 7（含主智能体）。需求与设计专项给出资料核查与桌面、窄屏观察。交互与视觉工作采用 Codex Designer 指定分支的固定版本。[登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/c4d1df9f7d8fdb8cc4e5a01d350e40477abd6438) · [设计参照](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

探索项目由 lit、method、reproduce 三位非作者分别签署。P05–P08 由 fieldreview 终审，P13、P14、P16 由 systemscheck 终审。P09、P10、P11、P12、P15 由未参与相应源码实现的主智能体独立终审。合计 24 份逐项终审记录。验收专项另将 16 个项目分别复制到干净目录，通过登记入口重跑，保存实际命令、结果与受测源码摘要。环境为 Linux x86_64、Python 3.12 及 Chromium 156。界面复验覆盖桌面与模拟触屏。[入口实跑记录](evidence/smoke.json)

源码、输入、成品和审查记录均在对应项目目录。整合分支为 `batch/20261203-28a1b902efaa`，公共索引用仓库生成器从当时的全部项目元数据重建。每项元数据记录受评提交和证据位置；共享登记在合入核对后记录最终保存提交。[公共索引](../../catalog/README.md) · [按主分支查看本批](https://github.com/juglanshutao-sudo/codex-random/tree/main/_lab/batches/20261203-28a1b902efaa)

## 验证边界与剩余问题

- 四项研究均限定了输入或模型。P01 保留有限项数与不同算术模型的区分。P02 以独立公平位为前提。P03 的漂移和换件延迟为合成模型，尚无独立仪器观测。P04 的总体统计限于所枚举的分数、分母和项数，单独证明的实例另列。
- P05–P08 以归档资料、公开规范或注明来源的教学样本复现工作流。P08 的细分长度由表格派生。P05、P06 与 P08 的排他发布并发证据来自 Linux，macOS 和 Windows 分支尚无实机复验。P10 查明了两个资料层级的数值差异，其现场地质原因仍未知。
- P09 的触摸操作通过浏览器模拟，实体触屏手感尚待验证。P12 的纸本已实际生成并用两个引擎逐句渲染，实体打印及裁装尚未试做。P15 已核实音频信号与时标，听者识别率尚未测量。
- P13 单个弱连通分量最多 16 点，较大的分解图可做组合查询。P14 计量的是保留点数，生产字体的最终压缩字节数还受打包方式影响。P16 的有限红蓝图受 18 边及状态预算限定。

各项具体边界、依赖与复现方法见项目 README 和独立报告。上述范围内的关键缺陷均已修正并复验。
