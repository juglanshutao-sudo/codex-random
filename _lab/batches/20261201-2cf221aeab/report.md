# 16 个项目 · 20261201-2cf221aeab

先玩一张 [Spore Toll 战役纸](../../../spore-toll--2cf221aeab--p09/campaign/field-sheets.pdf)，用铅笔决定菌落每回合往哪一格生长。想听一件作品，可以播放 [《Under Current》](../../../sonogram-letterpress--2cf221aeab--p16/examples/under-current/edition.wav)，再打开[原图与声谱反读对照](../../../sonogram-letterpress--2cf221aeab--p16/examples/under-current/proof.png)。想核查一个研究结论，可从 [Watt Ledger 的有限域反例](../../../watt-ledger--2cf221aeab--p03/evidence/study/report.json) 开始。

以下 16 项均已运行、独立审查与复验。P01–P04 为探索研发。计入需求配额的八项为 P05–P08、P10–P12 和 P14，分别依据打包发行、演出套底、数字保存、科学影像、绘图仪轨迹、教学调试、档案转录和栅格转面的公开工作流。各项目的 DESIGN.md 给出至少三个参照及其适用范围。需求证据说明工作流确实存在，未开展现场用户研究。

| 槽位 | 项目与源码 | 类别 | 核心机制 | 运行与验证结果 | 体验与审查 |
| --- | --- | --- | --- | --- | --- |
| P01 | [Station Influence · 删站影响账本](../../../plateau-ledger--2cf221aeab--p01/) | 工程科研 | 加权单调序列逐站删除影响；检验局部区块修复假设，与每次全量精确重拟合对照 | 486 组面板共 2,430 次整站删除；局部修补有 167 次与全局重拟合不同，23 组面板的最高影响站集合发生改变。 | [样本](../../../plateau-ledger--2cf221aeab--p01/evidence/leverage.json) · [审查](../../../plateau-ledger--2cf221aeab--p01/REVIEW.md) |
| P02 | [Runweir](../../../runweir--2cf221aeab--p02/) | 基础系统 | 在延迟分布突变时比较固定水位与过去延迟分位数自适应水位 | 10 个种子上 H1 均满足、H2 均未满足；另核对 210 行总体与分段指标和双路输出。 | [样本](../../../runweir--2cf221aeab--p02/evidence/study/conclusions.json) · [审查](../../../runweir--2cf221aeab--p02/REVIEW.md) |
| P03 | [Watt Ledger](../../../watt-ledger--2cf221aeab--p03/) | 工程科研 | 在线债务与逐期舍入对照精确离线最小最大前缀误差 | 3,375 个精确穷举案例中有 162 个在线解落后 1/4 Wh；等权 90 期以 630 次转移求出最优。 | [样本](../../../watt-ledger--2cf221aeab--p03/evidence/study/report.json) · [审查](../../../watt-ledger--2cf221aeab--p03/REVIEW.md) |
| P04 | [Thermal Step Atlas](../../../thermal-step-atlas--2cf221aeab--p04/) | 工程科研 | 用谱解区分线性稳定、能量守恒与局部正性 | 64 个预登记对照；刚性三节点反例修正后，热漂移降到 2.22×10⁻¹⁶ J。 | [样本](../../../thermal-step-atlas--2cf221aeab--p04/evidence/multiscale.json) · [审查](../../../thermal-step-atlas--2cf221aeab--p04/REVIEW.md) |
| P05 | [Epoch Ladder](../../../epoch-ladder--2cf221aeab--p05/) | 实用软件 | Debian策略版本序与明确pin优先级的降级约束 | 350 次 dpkg 版本比较、8 组 apt-cache 策略和候选优先级区间复验。 | [样本](../../../epoch-ladder--2cf221aeab--p05/evidence/sweep.json) · [审查](../../../epoch-ladder--2cf221aeab--p05/REVIEW.md) |
| P06 | [Cue Splice](../../../cue-splice--2cf221aeab--p06/) | 实用软件 | 半开匹配区间及精确drop-frame帧算术 | 98,219 个 FFmpeg 时码标签对照；可重开示例排练包，读出重复镜头及未使用的区间。 | [样本](../../../cue-splice--2cf221aeab--p06/evidence/rehearsal-edl.zip) · [审查](../../../cue-splice--2cf221aeab--p06/REVIEW.md) |
| P07 | [Preservetrace](../../../preservetrace--2cf221aeab--p07/) | 实用软件 | 按type+value及源/结果角色解析PREMIS对象、事件与代理的双向关系 | 国会图书馆样例的 11 个实体、3 条引用；另测两代来源与结果关系。 | [样本](../../../preservetrace--2cf221aeab--p07/evidence/upstream.json) · [审查](../../../preservetrace--2cf221aeab--p07/REVIEW.md) |
| P08 | [Frame Relay](../../../frame-relay-fits--2cf221aeab--p08/) | 实用软件 | 带方向切片的像素重排与线性WCS仿射转移 | 72 次裁图检查，原生 CFITSIO 重开；作者另用 WFPC2 观测像素核对了带反向轴的切片。 | [样本](../../../frame-relay-fits--2cf221aeab--p08/evidence/reverse.fits) · [审查](../../../frame-relay-fits--2cf221aeab--p08/REVIEW.md) |
| P09 | [Spore Toll](../../../spore-toll--2cf221aeab--p09/) | 游戏 | 酶预算与邻接生长竞速及位集求解 | 6 张可印刷战役地图，另有含 16 个可填写回合的长局样本、完整胜局轨迹和提示。 | [样本](../../../spore-toll--2cf221aeab--p09/campaign/field-sheets.pdf) · [审查](../../../spore-toll--2cf221aeab--p09/REVIEW.md) |
| P10 | [Threadletter](../../../threadletter--2cf221aeab--p10/) | 创作工具 | 奇点增广与欧拉巡游保持连笔 | TIDE 四条连笔保留 3,192 mm 着墨行程，固定字序的抬笔空移由 96 mm 降到 67.5 mm。 | [样本](../../../threadletter--2cf221aeab--p10/examples/tide/plate.svg) · [审查](../../../threadletter--2cf221aeab--p10/REVIEW.md) |
| P11 | [Chalkback · 双程序诊断](../../../chalkback--2cf221aeab--p11/) | 基础系统 | 双程序独立验证执行摘要后按命名变量的写入序号对齐，报告首个不一致见证及两个可重演的程序位置 | 比较缺陷版与修正版的两份可重放证书，定位第 2 次 total 写入：第 12 步写入 5，对照程序第 10 步写入 4。 | [样本](../../../chalkback--2cf221aeab--p11/evidence/paired-context.json) · [审查](../../../chalkback--2cf221aeab--p11/REVIEW.md) |
| P12 | [Stylebook Concordance](../../../stylebook-concordance--2cf221aeab--p12/) | 实用软件 | 改革空档与年首分解及历法日序往返 | 双年份及改革日边界；三组跨历法历史记录对读，两项相容、一项冲突。 | [样本](../../../stylebook-concordance--2cf221aeab--p12/evidence/example.jsonl) · [审查](../../../stylebook-concordance--2cf221aeab--p12/REVIEW.md) |
| P13 | [Lacuna Folio](../../../lacuna-folio--2cf221aeab--p13/) | 创作工具 | 按原文偏移分段著录与无隐藏原文的印版 | 实际输出 1,001 页并复核文件顺序；两份诗版的异文和断行可从 TEI 校勘表回放。 | [样本](../../../lacuna-folio--2cf221aeab--p13/evidence/proof.png) · [审查](../../../lacuna-folio--2cf221aeab--p13/REVIEW.md) |
| P14 | [Corner Cartographer](../../../corner-cartographer--2cf221aeab--p14/) | 基础系统 | 整数半边拼接与四邻接相切环拆分 | 65,656 个掩膜与 GEOS 对照；密实 640² 图的实测峰值内存从 152,168 降到 13,312 KiB，棋盘输入则增加。 | [样本](../../../corner-cartographer--2cf221aeab--p14/examples/atoll.wkt) · [审查](../../../corner-cartographer--2cf221aeab--p14/REVIEW.md) |
| P15 | [Escrow Almanac](../../../escrow-almanac--2cf221aeab--p15/) | 游戏 | 双方付价、承诺揭封与剩余回合安全界 | 两种可重开的九轮战役；样局纯策略保证分差 −6，混合策略均衡期望 −10/11。 | [样本](../../../escrow-almanac--2cf221aeab--p15/evidence/sample-match.json) · [审查](../../../escrow-almanac--2cf221aeab--p15/REVIEW.md) |
| P16 | [Sonogram Letterpress](../../../sonogram-letterpress--2cf221aeab--p16/) | 创作工具 | 连续相位分音和包络插值，重开PCM作STFT重建 | 两件可播放的灰度声谱版；从 WAV 反读核对图像，并保留微弱笔触的 16 位 PGM。 | [样本](../../../sonogram-letterpress--2cf221aeab--p16/examples/under-current/edition.wav) · [审查](../../../sonogram-letterpress--2cf221aeab--p16/REVIEW.md) |

## 复现与适用范围

从仓库根目录运行 `python3 _lab/batches/20261201-2cf221aeab/verify.py` 可依次检查全部项目。末尾添加槽位号可只查该项，如 `P03 P09`。各目录的 README 写有依赖和普通用户入口。全套在 Linux 上执行，项目使用 Python、NumPy、SciPy、mpmath、Pillow、文档渲染器及项目列明的原生工具。各自的 `evidence/primary.log` 保存主控复跑输出，独立意见和被审版本见 `reviews/`。设计文档保留当时的候选与预注册表述，当前状态以规范元数据、审查报告与本清单为准。

16 名负责人各承担一个槽位，宿主并发上限为主控加 6 个子任务。三名独立评审分别从研究问题、方法、反例复现检查每个探索项目。P01 和 P11 的初始项目与旧题重合，原登记作为历史保留；此表仅计数重登记、复核后的逐站删除研究与双程序分歧定位。[独立查重与替换依据](discovery/replacement-comparison.md)。普通项目由独立评审实跑，纸面、版画与声谱作品还进行了图像盲审。初审接受的项目继续针对参照差距深化，并复核受影响部分。主控直接参与 P02 的深层 JSON 修正、P03 的分母归一化与离线剪枝，以及 P06 的输入和覆盖表扩展。以上变更由相应独立评审复验。

热网络结论限于软件仿真。绘图与纸面作品检查到实际渲染和输出文件，未在物理绘图仪或打印机上试制。声音检查包括 PCM 解码、回读及虚拟音频设备播放，未做扬声器监听。FITS 处理限于显式声明的线性检测器坐标。声谱、纸面及命令行形式均可从仓库本地使用，无需公开部署。

[批次执行与登记依据](execution.md) · [候选和参照资料](discovery/) · [共同登记的接纳提交](https://github.com/juglanshutao-sudo/codex-random/commit/0250c2e62ba7bd4595f072a4c5a3ef17d0907993) · [批次保存分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-2cf221aeab) · [全库展示入口](../../catalog/README.md)

最终合批前从提交 `d6e59c5add17bb9736ab7c29f6b264a7d489f652` 导出本批独立源码树，在空目录依次执行全部 16 个入口，退出码为 0。复验前后逐字节检查，未改变或新增任何源码树文件。[全套运行输出](clean-run.log)
