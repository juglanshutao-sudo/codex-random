# 十六项作品的体验与复现

喜欢从作品入手，可以先读 P14 的双人分角谱，或下载 P15 的纸样。想试一个可核验的决策，可以在 P12 看第二步消元怎样决定整张图的最小宽度。要在厨房或车间试用，从 P06 和 P08 的演练工单开始。

下表中的命令在相应项目目录内运行。静态页面通过命令列出的本地端口打开，P11 由随附的 Python 服务计算。直接阅读成果时，图像、PDF、JSON 和 CLI 实录均可在仓库中打开。

## 探索研发

| 项目与用途 | 运行方法 | 实际产物 | 版本与审查 |
|---|---|---|---|
| [P01 回转称量台](../../../reversal-ledger--2ead--p01/README.md)　帮助磁滞建模学习者判断一组翻转曲线是否足以辨认开关阈值分布并预测未测路径。 | `python -B ledger.py examples/one-hole.json --nonnegative` | [打开展示](../../../reversal-ledger--2ead--p01/evidence/v3/one-hole.json) | V3 · 研究已复验 · [独立审查](../../../reversal-ledger--2ead--p01/reviews/README.md) |
| [P02 铰架秩证](../../../hinge-rank--2ead--p02/README.md)　帮助几何机构研究者区分杆数足够、图在一般位置刚性、给定坐标一阶刚性三种结论。 | `python -B hinge.py examples/leaf.json` | [打开展示](../../../hinge-rank--2ead--p02/evidence/brace-comparison.png) | V4 · 研究已复验 · [独立审查](../../../hinge-rank--2ead--p02/reviews/README.md) |
| [P03 环上前像普查](../../../ring-predecessor--2ead--p03/README.md)　帮助离散动力学研究者量化一阶局部规则在指定环长上丢失了多少历史。 | `python -B ring.py count 90 000000 --index 2` | [打开展示](../../../ring-predecessor--2ead--p03/evidence/summary.json) | V3 · 研究已复验 · [独立审查](../../../ring-predecessor--2ead--p03/reviews/README.md) |
| [P04 室友偏好修订谱](../../../roommate-repair--2ead--p04/README.md)　帮助匹配机制学习者测量一组严格的室友偏好距离出现稳定配对还差多少次邻位交换。 | `python -B bounds.py examples/two-cycles.json` | [打开展示](../../../roommate-repair--2ead--p04/evidence/two-cycles-bound.json) | V3 · 研究已复验 · [独立审查](../../../roommate-repair--2ead--p04/reviews/README.md) |

## 实用独立软件

| 项目与用途 | 运行方法 | 实际产物 | 版本与审查 |
|---|---|---|---|
| [P05 墨阶回正](../../../tone-ladder--2ead--p05/README.md)　印刷车间为单色印刷条件生成可复验的制版补偿表。 | `python tone.py examples/baseline.csv --target examples/target.csv --out first-run` | [打开展示](../../../tone-ladder--2ead--p05/evidence/v3-cli.txt) | V3 · 完成并通过独立复验 · [独立审查](../../../tone-ladder--2ead--p05/reviews/independent.md) |
| [P06 轮圈复测簿](../../../spoke-passes--2ead--p06/README.md)　自行车轮组技师在多轮调整后逐根检查左右侧张力的改善。 | `python -m http.server 8006 --bind 127.0.0.1` | [打开展示](../../../spoke-passes--2ead--p06/evidence/v3-paired.png) · [本地页面](../../../spoke-passes--2ead--p06/index.html) | V3 · 完成并通过独立复验 · [独立审查](../../../spoke-passes--2ead--p06/reviews/independent.md) |
| [P07 池边换棒单](../../../four-stroke-bench--2ead--p07/README.md)　泳队教练给同一组别的一支四人混合泳接力排首发，在允许登记一至两名候补时，提前印好任一名首发缺席后的逐棒换人单。 | `python -m http.server 8007 --bind 127.0.0.1` | [打开展示](../../../four-stroke-bench--2ead--p07/evidence/v3/tied-selected.pdf) · [本地页面](../../../four-stroke-bench--2ead--p07/index.html) | V3 · 完成并通过独立复验 · [独立审查](../../../four-stroke-bench--2ead--p07/reviews/independent.md) |
| [P08 净料采购单](../../../kitchen-yield-sheet--2ead--p08/README.md)　学校食堂备餐人员把多道菜的净料需要量换算为同一采购形态的批量采购单。 | `python -m http.server 8008 --bind 127.0.0.1` | [打开展示](../../../kitchen-yield-sheet--2ead--p08/examples/school-order.csv) · [本地页面](../../../kitchen-yield-sheet--2ead--p08/index.html) | V3 · 完成并通过独立复验 · [独立审查](../../../kitchen-yield-sheet--2ead--p08/reviews/independent.md) |

## 基础系统

| 项目与用途 | 运行方法 | 实际产物 | 版本与审查 |
|---|---|---|---|
| [P09 稳定子测量分支笔记](../../../clifford-notebook--2ead--p09/README.md)　量子计算学习者逐步核对 Clifford 线路的测量何时确定，何时产生等概率分支。 | `python notebook.py examples/four-qubit.circuit --choose 1` | [打开展示](../../../clifford-notebook--2ead--p09/evidence/v3-four-one.json) | V3 · 完成并通过独立复验 · [独立审查](../../../clifford-notebook--2ead--p09/reviews/independent.md) |
| [P10 双机循环词见证](../../../buchi-crossing--2ead--p10/README.md)　形式语言学习者判定两台 Büchi 自动机是否接受某个共同无限词，并核对两边的运行。 | `python crossing.py solve examples/empty.json --text` | [打开展示](../../../buchi-crossing--2ead--p10/evidence/v3/explained.txt) | V3 · 完成并通过独立复验 · [独立审查](../../../buchi-crossing--2ead--p10/reviews/independent.md) |
| [P11 晶胞消光分解台](../../../crystal-extinctions--2ead--p11/README.md)　晶体学学习者解释某条理想反射因何消失，或在编辑晶胞基元后重新出现。 | `python serve.py` | [打开展示](../../../crystal-extinctions--2ead--p11/evidence/v3-desktop-contrast.png) | V3 · 完成并通过独立复验 · [独立审查](../../../crystal-extinctions--2ead--p11/reviews/independent.md) |
| [P12 消元序与树分解检验台](../../../elimination-bags--2ead--p12/README.md)　图算法学习者找出一张小图的最小树宽，比较一个自选消元顺序造成的填边，并检查树分解证书。 | `python bags.py explain examples/min-fill-gap.gr` | [打开展示](../../../elimination-bags--2ead--p12/evidence/v3/after-8.txt) | V3 · 完成并通过独立复验 · [独立审查](../../../elimination-bags--2ead--p12/reviews/independent.md) |
| [P16 区间序证书编译台](../../../interval-order-studio--2ead--p16/README.md)　给并发模型和偏序课程的作者检验声明的完整先后关系能否由一条时间轴上的闭区间恰好实现，并为第三方交付可核查的成功或失败证书。 | `python studio.py compile examples/recorded/model.json` | [打开展示](../../../interval-order-studio--2ead--p16/evidence/v3-obstruction.explain.json) | V3 · 完成并通过独立复验 · [独立审查](../../../interval-order-studio--2ead--p16/reviews/independent.md) |

## 游戏

| 项目与用途 | 运行方法 | 实际产物 | 版本与审查 |
|---|---|---|---|
| [P13 过线与套线](../../../arc-rivals--2ead--p13/README.md)　两人共用一根八孔绣条。过线手想让线头交错，套线手想让一针包住另一针。打完一局后，双方能沿孔号复盘为什么有时必须主动送出一分。 | `python -m http.server 8013 --bind 127.0.0.1` | [打开展示](../../../arc-rivals--2ead--p13/evidence/v3/mobile-comparison.png) · [本地页面](../../../arc-rivals--2ead--p13/index.html) | V3 · 完成并通过独立复验 · [独立审查](../../../arc-rivals--2ead--p13/reviews/independent.md) |

## 视觉与交互作品

| 项目与用途 | 运行方法 | 实际产物 | 版本与审查 |
|---|---|---|---|
| [P14 冰川只借六个词](../../../glacier-sestina--2ead--p14/README.md)　让短篇文学读者替一条正在退去的冰川选择它将教给河流的词，读到这些词后来在下游做成了什么。 | `python -m http.server 8014 --bind 127.0.0.1` | [打开展示](../../../glacier-sestina--2ead--p14/evidence/v3/dual-score-000.pdf) · [本地页面](../../../glacier-sestina--2ead--p14/index.html) | V3 · 完成并通过独立复验 · [独立审查](../../../glacier-sestina--2ead--p14/reviews/independent.md) |
| [P15 第三个拇指印](../../../thumbstage--2ead--p15/README.md)　给读者一部可以现场表演、也能拿在手上翻的原创无字小剧：空游泳池里的水、队列与月光各自经过同一个夜晚。 | `python -m http.server 8015 --bind 127.0.0.1` | [打开展示](../../../thumbstage--2ead--p15/thumbstage-sample-a4.pdf) · [本地页面](../../../thumbstage--2ead--p15/index.html) | V3 · 完成并通过独立复验 · [独立审查](../../../thumbstage--2ead--p15/reviews/independent.md) |

## 复查来源与证据

每个项目说明均通往其源代码、样例、实验记录及适用范围。立项时查到的需求、研究先例、差异和三个参照按槽位存放在 [项目选题档案](briefs/) 中。执行环境、远端保存和仍待实物核验的项目见 [批次报告](report.md)。
