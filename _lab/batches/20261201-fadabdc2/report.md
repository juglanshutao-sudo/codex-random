# 批次 20261201-fadabdc2 · 16 项作品交付报告

本批共 16 项，覆盖 A 至 G 七类。四项探索各由三名独立评审承担文献、方法、复现与反例三项责任。七项以可追踪的需求证据计入配额，分别为 P05、P06、P07、P08、P11、P13 和 P16。每项均保留了首版、审查中发现的问题或差距、修正和深化版本。

先体验 [Reedline](../../../reedline--fadabdc2--p09/) 的双向吃子残局，再看 [Carbon Chorus 的 22 秒成片](../../../carbon-chorus--fadabdc2--p10/evidence/edition/carbon-chorus.mp4)。若想复现一次研究，可从 [Issue Clock](../../../issue-clock--fadabdc2--p03/docs/hard-budget.md) 的 38 个合法次序入手，逐项核对给定压力上限下的工期。

| 槽位、作品与源码 | 类别 | 能体验的机制 | 验证结果与实际证据 | 代码及验收 |
|---|---|---|---|---|
| [P01 · Passage Clock](../../../passage-clock--fadabdc2--p01/) | F | 调整出生死亡链偏置与边界，观察首达条件和稀有事件误差 | 稀有成功路径的平均时长为 50.8125 步，解析值约 51 步。 [证据](../../../passage-clock--fadabdc2--p01/evidence/conditioned-summary.csv) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/55bda6c29ab9d2149d5df2d308a2362472dc1ff8/passage-clock--fadabdc2--p01) · [独立复验](../../../passage-clock--fadabdc2--p01/docs/review.md) |
| [P02 · Window Gauge](../../../window-gauge--fadabdc2--p02/) | G | 改变滑窗宽度，查询分位数并回放突变后的恢复 | 逐行复核 115,200 条估计，其中 80,640 条用于主要留出对比；两组相位效应相差 10.645 个百分点。 [证据](../../../window-gauge--fadabdc2--p02/evidence/resonance/queries.csv.gz) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/51d43c25b2156080aaaa1fe728c2146bf7c5f3f4/window-gauge--fadabdc2--p02) · [独立复验](../../../window-gauge--fadabdc2--p02/docs/review.md) |
| [P03 · Issue Clock](../../../issue-clock--fadabdc2--p03/) | G | 在同一依赖图改变延迟与资源配置，比较关键路径优先和压力感知列表调度及最优值 | 7 个权衡样例中，11 个额外周期可分为 9 个必要周期和 2 个可避免周期。 [证据](../../../issue-clock--fadabdc2--p03/evidence/penalties.csv) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/51d43c25b2156080aaaa1fe728c2146bf7c5f3f4/issue-clock--fadabdc2--p03) · [独立复验](../../../issue-clock--fadabdc2--p03/docs/review.md) |
| [P04 · Particle Order](../../../particle-order--fadabdc2--p04/) | F | 对同一粒子云重排，比较不同重采样方法 | 288 项预测方差校验通过。温度读数可改变粒子排序效应的大小。 [证据](../../../particle-order--fadabdc2--p04/evidence/stress_phase_contrasts.csv) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/f603172a7f9157837cb4d6e72f7178122c4fdcf4/particle-order--fadabdc2--p04) · [独立复验](../../../particle-order--fadabdc2--p04/docs/review.md) |
| [P05 · Aperture Card](../../../aperture-card--fadabdc2--p05/) | C | 指定星像中心、目标孔径与天空圆环并复核每一笔背景扣除 | 78 帧有效观测的孔径比中位数为 0.864866，独立算法还复核了背景梯度。 [证据](../../../aperture-card--fadabdc2--p05/evidence/kepler-cadences.csv) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/3de329cbabb8268b33483ebdcbddda93c8a230fa/aperture-card--fadabdc2--p05) · [独立复验](../../../aperture-card--fadabdc2--p05/docs/review.md) |
| [P06 · Margin Anchor](../../../margin-anchor--fadabdc2--p06/) | C | 在文稿修订后核对旧批注还能否定位原引文，并输出可复核的重定位建议 | 两稿对照得到两条自动确认、一条人工裁决和一条引文缺失。 [证据](../../../margin-anchor--fadabdc2--p06/evidence/gettysburg-decision.json) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/7694e6a7ed67afd0d3298a7b9e48ee286b58391f/margin-anchor--fadabdc2--p06) · [独立复验](../../../margin-anchor--fadabdc2--p06/docs/review.md) |
| [P07 · Standby Book](../../../standby-book--fadabdc2--p07/) | C | 把排练提示单变成可追溯GO时间谱，比较一次手动触发或更改时长影响哪些提示 | 缺少手动 GO 时 S22 的开始范围为 3.250–25.250 秒，补录后确定为 17.850 秒。 [证据](../../../standby-book--fadabdc2--p07/evidence/observed-call-impact.json) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/51d43c25b2156080aaaa1fe728c2146bf7c5f3f4/standby-book--fadabdc2--p07) · [独立复验](../../../standby-book--fadabdc2--p07/docs/review.md) |
| [P08 · Concert Page](../../../concert-page--fadabdc2--p08/) | C | 检查MusicXML移调乐器的书写音是否给出预期实音并导出逐事件核对表 | 复核跨声部变调和八度加倍，出版谱例含 1,951 和 186 个音符事件。 [证据](../../../concert-page--fadabdc2--p08/evidence/verify-v3.txt) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/4c5efed31dced02e540a60cd8cd7a33e10b7e043/concert-page--fadabdc2--p08) · [独立复验](../../../concert-page--fadabdc2--p08/docs/review.md) |
| [P09 · Reedline](../../../reedline--fadabdc2--p09/) | B | 在原创残局及整盘对弈中选择趋近或退离吃子，并决定继续连走或停手 | 可用键盘完成连吃与停手，实战导出的 29 步棋谱可逐步重开。 [证据](../../../reedline--fadabdc2--p09/evidence/full-game.reedline.json) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/4c5efed31dced02e540a60cd8cd7a33e10b7e043/reedline--fadabdc2--p09) · [独立复验](../../../reedline--fadabdc2--p09/docs/review.md) |
| [P10 · Carbon Chorus](../../../carbon-chorus--fadabdc2--p10/) | A | 渲染一部用碳笔轨迹集体合写的短动画并可按种子再版 | 22 秒、528 帧的电影可重渲染。终笔落在净纸上的像素占比从 28.65% 提高到 100%。 [证据](../../../carbon-chorus--fadabdc2--p10/evidence/exhibition/cut-measurements.json) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/9b9c360fdbd1c49134bdc56b6bbe5a6ecefa52c1/carbon-chorus--fadabdc2--p10) · [独立复验](../../../carbon-chorus--fadabdc2--p10/docs/review.md) |
| [P11 · Office Interval](../../../office-interval--fadabdc2--p11/) | E | 从有独立占用标签的室内读数训练概率模型并复核未来时间段的预测误判 | 9,752 条读数中有 615 条判读分歧；光照规则单独判对 602 条，全模型单独判对 13 条。 [证据](../../../office-interval--fadabdc2--p11/evidence/diagnostics/intervals.csv) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/deaa9eebdffbe2f32984edba07958270bc9a9bd0/office-interval--fadabdc2--p11) · [独立复验](../../../office-interval--fadabdc2--p11/docs/review.md) |
| [P12 · Cover Clause](../../../cover-clause--fadabdc2--p12/) | G | 比较布尔函数的最小积之和，还原覆盖证书 | 一份旧格式证书可区分独占、代价必选、可替换、从未入选四类素蕴含项。 [证据](../../../cover-clause--fadabdc2--p12/evidence/four-covers.proof.json) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/4c5efed31dced02e540a60cd8cd7a33e10b7e043/cover-clause--fadabdc2--p12) · [独立复验](../../../cover-clause--fadabdc2--p12/docs/review.md) |
| [P13 · Press Trace](../../../press-trace--fadabdc2--p13/) | D | 编写舞者队形关键位及换位，自动排练和导出走位谱 | 在 8 页排练 PDF 中回读了跨 6 张卡片的 66 个精确拍点及坐标。 [证据](../../../press-trace--fadabdc2--p13/evidence/verification.txt) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/4c5efed31dced02e540a60cd8cd7a33e10b7e043/press-trace--fadabdc2--p13) · [独立复验](../../../press-trace--fadabdc2--p13/docs/review.md) |
| [P14 · Rational Lantern](../../../rational-lantern--fadabdc2--p14/) | G | 给出测量区间，找该区间中分母最小的精确分数并核查证明 | 在给定 π 的测量区间，最小分母为 113，第二个不同分母为 15,375，两项均有可验证证书。 [证据](../../../rational-lantern--fadabdc2--p14/evidence/second-pi.json) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/7b47d457b37e7fb350561f8986aa5433957c1cd5/rational-lantern--fadabdc2--p14) · [独立复验](../../../rational-lantern--fadabdc2--p14/docs/review.md) |
| [P15 · Proof of Weights](../../../proof-of-weights--fadabdc2--p15/) | B | 在多轮议会中通过有限提案权和投票计数推断隐藏偏好并达成章程 | 通过合并投票推断偏好，三幕保证策略最坏分别需要 5、6、7 次付费询问。 [证据](../../../proof-of-weights--fadabdc2--p15/evidence/revisions/counterexample-enumeration.json) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/4d26d934a0236e02666f6c42c39d98b1d7303f3e/proof-of-weights--fadabdc2--p15) · [独立复验](../../../proof-of-weights--fadabdc2--p15/docs/review.md) |
| [P16 · Knotfolio](../../../knotfolio--fadabdc2--p16/) | D | 编写多股辫子的交叉谱，校验末端顺序，导出可重印的编织指令 | 同一自由端顺序可能在第 10 和 22 行出现；借最后一次交叉可确定恢复点，输出制作、拆编和 A6 书签。 [证据](../../../knotfolio--fadabdc2--p16/evidence/recovery/row-22.pdf) | 已完成 · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/606b8968291ff83cc3f1d1ebee70a71c9a4b1f4a/knotfolio--fadabdc2--p16) · [独立复验](../../../knotfolio--fadabdc2--p16/docs/review.md) |

## 四项研究的结论

- **Passage Clock**　在声明范围内获得支持。稀有成功路径的平均时长为 50.8125 步，解析值约 51 步。条件采样使用已知的命中概率函数；反向漂移对照限于均匀链。 [方法与结果](../../../passage-clock--fadabdc2--p01/docs/conditioned-results.md)
- **Window Gauge**　在声明范围内获得支持。逐行复核 115,200 条估计，其中 80,640 条用于主要留出对比；两组相位效应相差 10.645 个百分点。留出周期与信号发生器有限，区间描述这组实验。 [方法与结果](../../../window-gauge--fadabdc2--p02/docs/resonance-results.md)
- **Issue Clock**　在声明范围内获得支持。7 个权衡样例中，11 个额外周期可分为 9 个必要周期和 2 个可避免周期。硬预算精确查询上限为 8 条指令，周期模型不等价于实机。 [方法与结果](../../../issue-clock--fadabdc2--p03/docs/hard-budget.md)
- **Particle Order**　仅部分获得支持。288 项预测方差校验通过。温度读数可改变粒子排序效应的大小。原始顺序跟踪比较没有分出胜负。扩展研究测量合成温度模型。 [方法与结果](../../../particle-order--fadabdc2--p04/docs/phase-bridge.md)

P01、P02、P04 的部分深化实验设计和结果位于同一首次收录它们的 Git 提交。由此可核验方案内容、数据和复现结果，单凭该 Git 历史不能独立证明采集前已锁定全部细节。各原始注册实验与后续扩展在项目记录中分别标明。

## 执行与回查

同一批次使用共同登记序号 610–625。候选研究、因其他批次已登记而替换的方向、最终承诺见 [发现与避重记录](discovery.md)。[共同登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/1b4bd5c04280af0ccdeb293be8a441a873b08e9a) · [实时登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-fadabdc2)

需求依据分别对应七种可观察的工作。P05 有 [真实观测与测光工具对照](../../../aperture-card--fadabdc2--p05/docs/references.md)，P06 有 [批注工具的复现问题和历史手稿](../../../margin-anchor--fadabdc2--p06/README.md)，P07 有 [QLab 排练工作流](../../../standby-book--fadabdc2--p07/docs/references.md)，P08 有 [出版谱例与移调校对](../../../concert-page--fadabdc2--p08/docs/sources.md)，P11 有 [公开办公场所观测与既有预测方法](../../../office-interval--fadabdc2--p11/docs/sources.md)，P13 有 [舞者路线规划与舞台教学资料](../../../press-trace--fadabdc2--p13/docs/charter.md)，P16 有 [两位制作者的编织教程和 NRICH 教学任务](../../../knotfolio--fadabdc2--p16/evidence/sources.md)。来源中的直接观察与作品提出的设计判断可在各记录中逐项回查。

Linux x86-64；Python 3.12.14、Node.js 24.22.3、Chromium 156、FFmpeg 7.1.5。项目按各自 README 所列依赖运行。总并发上限 7，主智能体占一个席位，剩余六席用于分波开发与评审。16 名项目负责人各自负责独立目录，6 名评审者合计执行 24 项初评任务，修正后按固定提交复验。主智能体协助修复了精确边界、输入校验与教学输出等问题，并负责 Git、集成和回读。开发者均未计入本人项目的独立评审。P14 的负责人另为 P10 做了不读创作说明的九帧盲看。

视觉作品保存实际渲染或运行截图，视觉评审保留盲看记录。网页游戏通过桌面及模拟触屏验证，纸艺、排练和传感器应用的实体条件见各项目局限。作品采用静态仓库交付，本批没有部署长期运行的公网服务。

从任意项目进入 README 可复现其主流程、查看来源、适用的数据或第三方材料条款。仓库根运行下列命令可验证所有规范记录、评审引用和展示摘要，再核对全库目录。验证科学或交互结果请使用各项目的独立命令。

```sh
python3 -B _lab/batches/20261201-fadabdc2/verify.py
python3 -B _lab/catalog/build.py --check
```

复跑整个批次时，从根目录执行 `python3 -B _lab/batches/20261201-fadabdc2/replay.py --logs new-logs --jobs 3`。脚本从每个已审提交导出独立目录。先依各项目 README 安装验证依赖，FITS 项目可通过环境变量 `P05_PYTHON` 选择其单独的解释器，`P05_M67` 指向具有指定校验和的 M67 原始文件。浏览器验证会使用本机临时端口。见 [本次 16 份干净复跑日志](acceptance/summary.json)。

[按作品浏览](README.md) · [公共目录](../../catalog/README.md) · [工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-fadabdc2)

## 主分支与共同登记回执

16 个项目和批次报告已合入默认分支。主智能体逐项比较了远端 Git 目录树与验收分支，16 项全部相同。公共目录从 801 项增至 817 项，逐份核对了来源文件摘要。共同登记的 P01–P16 均已回读为 `completed`。

[源码定稿](https://github.com/juglanshutao-sudo/codex-random/commit/2c491a0fbb8c88b3f60a8f8d79695d95bd741018) · [首次完整合入 main](https://github.com/juglanshutao-sudo/codex-random/commit/4d166225ae28dc6bcc89702d6db64ecd8b817deb) · [已完成的共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/7fb9f1eb48d8de09d93eaeb52eb71b8678e01291/registry/20261201-fadabdc2) · [逐项目 Git 树回执](delivery.json)

[独立打包复核](integration-review.md)记录了登记、用户入口和本地链接的核对。报告指出的 P02 留出样本数、P13 打印验证命令和授权表述均已修正。公共目录在最新默认分支上生成，生成器的 `--check` 通过。
