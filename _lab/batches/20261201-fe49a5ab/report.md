# 研发实验室 · 批次 20261201-fe49a5ab

16 个独立作品覆盖数值研究、资料整理、创作与游戏。已合入默认分支并通过独立复验 **16/16** 项，其中探索研究 **4/4** 项、计入真实需求配额的项目 **6 项**（要求至少 4 项）。各作品保留自己的源码、运行示例和评审记录。

[开工、工具与去重记录](launch.md) · [16 项与 6 个备选](candidates.json) · [受检代码版本](versions.json) · [发布验收记录](verification.json) · [远端保存核对](receipt.md)

## 三个可以深入体验的作品

1. **玩完一个潮季，再回去只改一次闸位。** 先预演水位，接收鸟群并完成八潮。季末挑一次未能安置足够候鸟的决定，比较替代闸位，沿新分支走到终点。查看同一批来鸟如何因先前的选择而有不同去向。[Tidal Council 玩法与本地启动](../../../tidal-council--fe49a5ab--p09/README.md)
2. **亲手推翻一个校准直觉。** 打开 Calibridge 的分解图，比较 1024 个标签下的稳定分布和排序反转分布。排序反转时保序预测的平方可靠性误差仅 0.00110，合并高低风险人群却损失了 0.04618 的分辨力。运行实验后可用逐种子数据复算。[Calibridge 分解与复现](../../../calibridge--fe49a5ab--p02/docs/decomposition.md)
3. **追查一篇文献为何升了 716 名。** 重放 20 次实际纳入或排除决定，再比较第 5 与第 20 版。打开原文与词项贡献后，可以核对 statistical 一词怎样把这篇文章从零分并列推到第 585 名。排名变化来自训练集，五折留出结果单列于作品表。[Relevance Desk 回放命令](../../../relevance-desk--fe49a5ab--p13/README.md)

## 作品与实测

作品名链接到运行与复现说明。浏览器作品通过本地静态服务器打开，命令行作品的输入、示例和源码均在各自目录中。

| 槽位与作品 | 类别 | 谁用它做什么 | 已测结果 | 成果与复验 |
| --- | --- | --- | --- | --- |
| P01 [SumLedger](../../../sumledger--fe49a5ab--p01/README.md) | 工程科研 | 数值分析人员核验浮点求和的排列敏感性 | 五项相消向量的 120 种排列中，Neumaier 求和正确舍入 56 次，fsum 为 120 次。可逐步追到丢失的单位。 | [样例](../../../sumledger--fe49a5ab--p01/evidence/nested-trace.txt) · [实测](../../../sumledger--fe49a5ab--p01/evidence/nested-orders.csv) · [独立审查](../../../sumledger--fe49a5ab--p01/REVIEW.md)<br>V3 · 独立复验通过 |
| P02 [Calibridge](../../../calibridge--fe49a5ab--p02/README.md) | 工程科研 | 模型评估者比较有限校准样本下的概率解释 | 稳定条件下，相对原分数，保序校准用 32 个标签使 Brier 上升 0.01885，1024 个使其下降 0.01157。另用 64 个种子确认大样本方向。 | [样例](../../../calibridge--fe49a5ab--p02/evidence/decomposition.png) · [实测](../../../calibridge--fe49a5ab--p02/evidence/confirmation-pairs.csv) · [独立审查](../../../calibridge--fe49a5ab--p02/REVIEW.md)<br>V3 · 独立复验通过 |
| P03 [Fillfront](../../../fillfront--fe49a5ab--p03/README.md) | 基础系统 | 稀疏计算研究者比较消元次序 | 同一棵 255 点树，自然顺序的峰值前沿为 129，动态最小度为 2。另有小图反例，能逐步回放贪心次序多补的一条边。 | [样例](../../../fillfront--fe49a5ab--p03/evidence/numeric-cancellation.json) · [实测](../../../fillfront--fe49a5ab--p03/evidence/study.tsv) · [独立审查](../../../fillfront--fe49a5ab--p03/REVIEW.md)<br>V4 · 独立复验通过 |
| P04 [Tickcarry](../../../tickcarry--fe49a5ab--p04/README.md) | 工程科研 | 媒体工程师研究音频采样数分配给分数帧率时的累计偏移 | 48 kHz、30000/1001 fps 下，逐帧取整使 300 帧多出 120 个采样。分数余数随连续节目保留时，试验中的累计边界全部对齐。 | [样例](../../../tickcarry--fe49a5ab--p04/evidence/trim.csv) · [实测](../../../tickcarry--fe49a5ab--p04/evidence/study.csv) · [独立审查](../../../tickcarry--fe49a5ab--p04/REVIEW.md)<br>V3 · 独立复验通过 |
| P05 [CuePair](../../../cuepair--fe49a5ab--p05/README.md) | 实用软件 | 双语字幕校订者对照两个已上时轴的语言版本 | 同片 NASA 英西字幕得到 113 组充分时间匹配。另一独立配音版本的 29 组全部留给校订者复核。 | [样例](../../../cuepair--fe49a5ab--p05/examples/porch-transcript.txt) · [实测](../../../cuepair--fe49a5ab--p05/EVIDENCE.md) · [独立审查](../../../cuepair--fe49a5ab--p05/REVIEW.md)<br>V3 · 独立复验通过 |
| P06 [Servicefold](../../../servicefold--fe49a5ab--p06/README.md) | 实用软件 | 公交数据维护者找出线路上误配的停站位置 | 赫尔辛基 HSL 实际班次的 27 个站点，与完整约 91 MB 数据包得出相同结果。站点到拟合位置的均方根距离为 2.99 米。 | [实测](../../../servicefold--fe49a5ab--p06/evidence/full-feed.txt) · [独立审查](../../../servicefold--fe49a5ab--p06/REVIEW.md)<br>V3 · 独立复验通过 |
| P07 [HDU Atlas](../../../hduatlas--fe49a5ab--p07/README.md) | 实用软件 | 观测档案人员检查科学相机的多扩展 FITS 图像 | 从 Kepler 孔径图截取 4×3 窗口，用 CFITSIO 重开成品，回查 12 个像素及其母图坐标。 | [样例](../../../hduatlas--fe49a5ab--p07/evidence/aperture-stamp.fits) · [实测](../../../hduatlas--fe49a5ab--p07/evidence/v3-stamp.txt) · [独立审查](../../../hduatlas--fe49a5ab--p07/REVIEW.md)<br>V3 · 独立复验通过 |
| P08 [Brickbill](../../../brickbill--fe49a5ab--p08/README.md) | 实用软件 | 积木模型作者核对 LDraw MPD 模型的逐色零件及子组件用量 | 对星际驱逐舰 MPD 的 136 个文件块展开备料，得到 205 行零件与颜色组合、3037 件实体引用。逐实例遍历复核了全部行。 | [样例](../../../brickbill--fe49a5ab--p08/evidence/star-destroyer.csv) · [实测](../../../brickbill--fe49a5ab--p08/evidence/star-check.txt) · [独立审查](../../../brickbill--fe49a5ab--p08/REVIEW.md)<br>V3 · 独立复验通过 |
| P09 [Tidal Council](../../../tidal-council--fe49a5ab--p09/README.md) | 游戏 | 玩家在有限轮内经营潮口候鸟停歇地 | 同一游戏季的 161 只到鸟，从一次闸门决策重新分支后，安置数从 119 变为 120。浏览器测过季末、续玩、双标签页和触屏。 | [界面源码](../../../tidal-council--fe49a5ab--p09/index.html) · [实测](../../../tidal-council--fe49a5ab--p09/evidence/browser.txt) · [独立审查](../../../tidal-council--fe49a5ab--p09/REVIEW.md)<br>V3 · 独立复验通过 |
| P10 [Strata Press](../../../strata-press--fe49a5ab--p10/README.md) | 交互艺术 | 观众切入虚构地层，制作断层版画 | 编辑断层的先后顺序，观察年轻岩层怎样覆盖旧断层。在 Chromium 中复核桌面导出及移动端 200% 细览；旧配方的 165 个阶段仍能逐字节重建原 SVG。 | [界面源码](../../../strata-press--fe49a5ab--p10/index.html) · [实测](../../../strata-press--fe49a5ab--p10/evidence/browser-v3.txt) · [独立审查](../../../strata-press--fe49a5ab--p10/REVIEW.md)<br>V3 · 独立复验通过 |
| P11 [Fretwalk](../../../fretwalk--fe49a5ab--p11/README.md) | 创作工具 | 弦乐演奏者确定音序在不同把位上的可行指法 | 为《两只老虎》选定指法路径，导出 MusicXML。Verovio 重开一页谱面，32 个音的弦位、品位和时值逐项匹配。 | [样例](../../../fretwalk--fe49a5ab--p11/evidence/frere-jacques.musicxml) · [实测](../../../fretwalk--fe49a5ab--p11/evidence/editor-import.txt) · [独立审查](../../../fretwalk--fe49a5ab--p11/REVIEW.md)<br>V3 · 独立复验通过 |
| P12 [Replygrove](../../../replygrove--fe49a5ab--p12/README.md) | 实用软件 | 邮件档案编辑者从本地邮件集合恢复会话脉络 | 读取 Apache HTTP Server 一个月的 119 封公开邮件，复核原件偏移。原创样本另展示缺信、重复 ID 与成环的父项声明。 | [样例](../../../replygrove--fe49a5ab--p12/evidence/ancestry.txt) · [实测](../../../replygrove--fe49a5ab--p12/evidence/public-archive.md) · [独立审查](../../../replygrove--fe49a5ab--p12/REVIEW.md)<br>V3 · 独立复验通过 |
| P13 [Relevance Desk](../../../relevance-desk--fe49a5ab--p13/README.md) | 机器学习应用 | 资料研究人员通过标记相关及不相关文档重新训练检索排序 | 在 1698 个带人工纳入决定的标题上做五折留出，宏平均 AP 由 0.1409 升至 0.1861。SQLite 会话可重载，逐词解释某篇排名为何改变。 | [样例](../../../relevance-desk--fe49a5ab--p13/evidence/revision-comparison.txt) · [实测](../../../relevance-desk--fe49a5ab--p13/evidence/metrics.csv) · [独立审查](../../../relevance-desk--fe49a5ab--p13/REVIEW.md)<br>V3 · 独立复验通过 |
| P14 [Wavecue](../../../wavecue--fe49a5ab--p14/README.md) | 创作工具 | 采样制作者把 WAV 切成可复用的循环音频 | 公开长笛采样生成 8 周期、33176 帧的 WAV。重读音频测得混合区相关系数 0.9957，可下载检查切点。 | [样例](../../../wavecue--fe49a5ab--p14/evidence/audition.wav) · [实测](../../../wavecue--fe49a5ab--p14/evidence/flute-check.json) · [独立审查](../../../wavecue--fe49a5ab--p14/REVIEW.md)<br>V3 · 独立复验通过 |
| P15 [Lantern Parity](../../../lantern-parity--fe49a5ab--p15/README.md) | 游戏 | 玩家通过有限按钮点亮指定星图，获得可解释提示 | 三章起始局面的最短解分别是 2、4、8 步。用键盘逐章解完，在演练里逐灯核对翻转奇偶，触屏视口和重开存档均受测。 | [界面源码](../../../lantern-parity--fe49a5ab--p15/index.html) · [实测](../../../lantern-parity--fe49a5ab--p15/evidence/v3-browser.txt) · [独立审查](../../../lantern-parity--fe49a5ab--p15/REVIEW.md)<br>V3 · 独立复验通过 |
| P16 [Finiteglass](../../../finiteglass--fe49a5ab--p16/README.md) | 基础系统 | 语言工具开发者压缩有限自动机并找出两个识别器何时分歧 | 比较两个 JSON 数字识别器，返回最短区分词 00，可按字符回放两侧状态。最小化结果同时保留原态映射。 | [实测](../../../finiteglass--fe49a5ab--p16/evidence/difference.json) · [独立审查](../../../finiteglass--fe49a5ab--p16/REVIEW.md)<br>V3 · 独立复验通过 |

## 四项实验

左上统计指定 36 种顺序中的正确舍入次数。右上比较保序校准与原分数，点低于零代表风险下降。左下展示消元次序对二叉树峰值前沿的影响。右下展示不同分包下的累计音频采样误差，以连续节目起点计时。

![四项实验结果图](research.png)

[求和结果](../../../sumledger--fe49a5ab--p01/evidence/summary.json) · [概率风险](../../../calibridge--fe49a5ab--p02/evidence/main/contrasts.csv) · [稀疏消元](../../../fillfront--fe49a5ab--p03/evidence/study.tsv) · [时钟误差](../../../tickcarry--fe49a5ab--p04/evidence/study.csv) · [由原始数据重画四图](plot_studies.py)

## 三张真实桌面画面

点击缩略图查看完整截图。每张来自运行中的 Chromium，作品说明中另有手机视图、操作步骤与交互测试。

| Tidal Council · 预演下一潮 | Strata Press · 调整断层次序 | Lantern Parity · 对照目标星图 |
| --- | --- | --- |
| <a href="../../../tidal-council--fe49a5ab--p09/evidence/desktop.png"><img src="../../../tidal-council--fe49a5ab--p09/evidence/desktop.png" width="300" alt="Tidal Council 运行中的桌面截图"></a> | <a href="../../../strata-press--fe49a5ab--p10/evidence/desktop.png"><img src="../../../strata-press--fe49a5ab--p10/evidence/desktop.png" width="300" alt="Strata Press 运行中的桌面截图"></a> | <a href="../../../lantern-parity--fe49a5ab--p15/evidence/desktop.png"><img src="../../../lantern-parity--fe49a5ab--p15/evidence/desktop.png" width="300" alt="Lantern Parity 运行中的桌面截图"></a> |

## 需求依据与适用范围

六个需求项目可以沿公开资料回查原工作流。[双语字幕合并与句对齐](../../../cuepair--fe49a5ab--p05/EVIDENCE.md) · [GTFS 停站顺序警告](../../../servicefold--fe49a5ab--p06/README.md) · [Kepler 孔径扩展工作流](../../../hduatlas--fe49a5ab--p07/docs/sources.md) · [模型作者的完整用件清单请求](../../../brickbill--fe49a5ab--p08/docs/sources.md) · [邮件档案的会话重建](../../../replygrove--fe49a5ab--p12/docs/design.md) · [系统综述的人工标注与重排](../../../relevance-desk--fe49a5ab--p13/docs/design.md)。

研究结论带有具体实验条件。SumLedger 在指定的 32 个乱序样本上反驳了配对求和优于顺序累加的预测。Calibridge 使用有已知真值的离散模拟。Fillfront 的峰值指标计数符号前沿中的顶点。Tickcarry 测量分配给视频帧的样本数，硬件同步精度仍需另测。

Relevance Desk 的五折结果只覆盖一项系统综述和标题文本。CuePair 的 113 组匹配依据出现时间，译义仍由校订者判定。Fretwalk 验证了记谱格式与音位约束；Wavecue 提供可下载的 WAV 和波形指标，真实演奏舒适度与主观听感仍需演奏者或听众评判。

## 复验与保存

批次由一名协调者与 16 名项目负责人分波完成，并发上限为 7。四项探索各有文献、方法和复现三项独立责任；其他作品逐项接受独立评审，有界面作品另有截图盲审。Linux 环境中按需使用 CPython 3.12、Node 24、Chromium 156 和 Playwright。各项目记录自己的额外依赖。

两次从干净归档或工作树运行，16 个项目的 140 个命名测试以及灯阵的两个断言程序全部通过。三件浏览器作品在 Chromium 桌面与模拟触屏视口运行。Wavecue 的浏览器实际播放至 1.474489 秒，Web Audio 检测到非零波形。实体手机、实体打印机与扬声器听感不在本次实测范围。[播放测量](checks/audio-playback.json) · [重跑测试](verify.py)

[逐项范围及需求证据审计](checks/scope-audit.md) · [逐项目代码提交与评审者](versions.json) · [初审与修正复验原件](reviews) · [批次最终验证](verification.json) · [远端分支与保存凭据](receipt.md)

[共享登记分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-fe49a5ab) · [目标仓库](https://github.com/juglanshutao-sudo/codex-random)
