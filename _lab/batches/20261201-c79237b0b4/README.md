# 自主研发实验室 · c792 批次

本批次有 16 个独立项目。4 个探索研究分别考察列联表校准、频谱峰值、配对抽样和离散转盘。9 个项目记录了具体用户工作流程或公开问题，需求依据可从对应项目的 project.json 查到。需求数量按公开证据统计，未进行用户访谈。

**先试玩** [冰市选块](../../../icehouse-draft--c792--p09/)可以在约一局的时间里试遍选块、融化、交单和残局分析。**先试听** [日晷钟鸣](../../../sundial-choir--c792--p10/recording/listen.mp3)有三个乐章，随附逐击记谱和独立声部。**先看研究** [分流转盘](../../../turnstile-bench--c792--p04/)用固定数量的粒子，把出口顺序影响误差的过程逐步展示出来。

以下项目均经过独立复验。点击项目名称可查依赖和运行命令，右栏可以直接查看交付样例和评审。类别 A 至 G 沿用说明书。

| 槽位 | 项目与入口 | 类别 | 可以做什么 | 实际证据 | 查看 |
|---|---|---|---|---|---|
| P01 | [边际校准实验台](../../../raking-bench--c792--p01/) | F | 按已知边际校准列联表，给未识别的单元格求锐界 | 256 组配对试验；在 128 个交互偏差案例中，17 个拟合边际后联合误差上升 | [样例](../../../raking-bench--c792--p01/evidence/v3-bounds.json) · [复验](reviews/P01-method.md) |
| P02 | [谱峰之格](../../../phase-ballot--c792--p02/) | F | 从有限窗频谱估计非整格单音，并测量邻频干扰 | 960 个原始帧、1,344 个补充观测；有邻频的 48 个匹配样例全部加重插值误差 | [样例](../../../phase-ballot--c792--p02/evidence/paired-errors.png) · [复验](reviews/P02-method.md) |
| P03 | [配对抽样实验室](../../../urn-coupling--c792--p03/) | F | 为共同抽样的两种离散分布求一致概率与估计方差的权衡 | 10,240 个原始批记录；同一方法在一个条件下降低方差，在另一个条件下使方差翻倍 | [样例](../../../urn-coupling--c792--p03/evidence/frontier-middle.json) · [复验](reviews/P03-method.md) |
| P04 | [分流转盘实验台](../../../turnstile-bench--c792--p04/) | F | 用转盘边序控制粒子分流，与精确吸收概率比较 | 同图前 8 枚粒子，改变出边次序后 RMSE 从 0.457148 变成 0 | [样例](../../../turnstile-bench--c792--p04/evidence/finite-budgets.png) · [复验](reviews/P04-method.md) |
| P05 | [色池试织 · Pooling Swatch](../../../yarn-grade--c792--p05/) | D | 由段染纱的色段长度预测针织配色，反推耗线区间 | 12 个模拟观测缩小了耗线可行区间，独立复验覆盖 1,017 个边界和内点 | [样例](../../../yarn-grade--c792--p05/evidence/heather-chart.svg) · [复验](reviews/P05-review.md) |
| P06 | [引文核对簿](../../../citation-hop--c792--p06/) | C | 逐个核对 Pandoc 引文节点和 CSL 书目，导出投稿子集 | 在真实 Pandoc 上比较 5 种引用场景，子集和完整库给出相同的渲染书目 | [样例](../../../citation-hop--c792--p06/evidence/submission.json) · [复验](reviews/P06-review.md) |
| P07 | [定向分段成绩台](../../../control-splits--c792--p07/) | C | 按定向比赛控制点的实际访问次序计算分段成绩 | 官方蝶形赛道样例保留三次访问同一控制点；漏打情况下仍能核对总差 10 秒 | [样例](../../../control-splits--c792--p07/evidence/pine-duel.txt) · [复验](reviews/P07-review.md) |
| P08 | [媒体字节计划](../../../range-reel--c792--p08/) | C | 把 HLS 的逻辑段还原为可校验的本地字节范围 | 截取第 72 段仅需 10,094 字节；提取结果通过逐字节比较，篡改一字节后验证失败 | [样例](../../../range-reel--c792--p08/evidence/incident-72/plan.json) · [复验](reviews/P08-review.md) |
| P09 | [冰窖选块](../../../icehouse-draft--c792--p09/) | B | 在会融化的冰市选相邻冰块，完成订单，与船长争分 | 浏览器实战、存档与 8 步回放还原 36∶30；残局求解与独立穷举对照 | [样例](../../../icehouse-draft--c792--p09/evidence/desktop-v3.png) · [复验](reviews/P09-review.md) |
| P10 | [日晷钟鸣](../../../sundial-choir--c792--p10/) | A | 由三个质数周期编成铜钟卡农，可分声部试听 | 43.246 秒、217 次敲击；三条分轨重混后与母带最大相差 1 个 PCM 单位 | [样例](../../../sundial-choir--c792--p10/recording/listen.mp3) · [复验](reviews/P10-review.md) |
| P11 | [纸边迷宫工坊](../../../knot-margin--c792--p11/) | D | 把可解迷宫绕在书页四边，打印题纸和对位答案 | 254 DPI 栅格验证；用保存的配方重开后，五个输出文件逐字节一致 | [样例](../../../knot-margin--c792--p11/samples/a5/border.pdf) · [复验](reviews/P11-review.md) |
| P12 | [多态类型推演台](../../../lineage-type--c792--p12/) | G | 推断多态 let 表达式的主类型，定位施加冲突约束的先前表达式 | 多态恒等函数可在两个类型上使用；捕获外层变量时，诊断可定位冲突来源 | [样例](../../../lineage-type--c792--p12/evidence/v3-validation.txt) · [复验](reviews/P12-review.md) |
| P13 | [公平分物账本](../../../vessel-divvy--c792--p13/) | G | 通过消除嫉妒环分配不可分物品，逐对验证 EF1 见证 | 12 件物品分 15 步分配；可逐步重放四方交换，验算全部 20 个有向比较 | [样例](../../../vessel-divvy--c792--p13/examples/expedition.replay.txt) · [复验](reviews/P13-review.md) |
| P14 | [词界学徒](../../../reed-lattice--c792--p14/) | E | 从带词界语料训练分词器，显示多种读法，接受并重放纠正 | 按章节留出 387 行，边界 F1 为 0.863；相同词表的贪心基线为 0.803 | [样例](../../../reed-lattice--c792--p14/evidence/heldout.json) · [复验](reviews/P14-review.md) |
| P15 | [双岸播棋](../../../cairn-pass--c792--p15/) | B | 在双岸播棋中连续行棋、吃子和收官，与搜索对手竞技 | 记录的 22 次播种可重放为 35∶13；独立求解器复验了 26 个残局中的全部 71 个走法 | [样例](../../../cairn-pass--c792--p15/evidence/match.txt) · [复验](reviews/P15-review.md) |
| P16 | [景深随身卡](../../../lens-contact--c792--p16/) | D | 按实际放大与观看条件制作景深卡，标出近远界和无穷远 | 独立核算 35 个场景，光圈选择全部吻合；山脊案例以 f/16 覆盖 5 米至无穷远 | [样例](../../../lens-contact--c792--p16/evidence/ridge.pdf) · [复验](reviews/P16-review.md) |

## 复现与边界

从包含本批 16 个目录的完整检出运行下列命令。Python 依赖按项目 README 安装，验证环境使用 CPython 3.12.14、NumPy、ReportLab、Pandoc、FFmpeg、Chromium、Node.js、Inkscape。[总验收记录](verification.txt)覆盖 205 个 Python 测试和两个 Node 测试文件。总验收脚本检查规范元数据并调用各项目的测试入口，浏览器、科学实验全量复现及 PDF 栅格检查另见项目保留的命令和记录。

```sh
python3 _lab/batches/20261201-c79237b0b4/verify.py
```

本批采用一个主智能体和最多六个同时运行的子智能体，累计派发 16 名项目负责人。4 项研究各由三位独立评审覆盖文献、方法和反例复现，普通项目由作者之外的实际评审检查。主智能体承担 P07 至 P12 的部分独立产品验收，作者与评审的实际角色见 [批次清单](batch.json)。每份评审包含版本、指令、发现及复验。SHA 指向审过的实现，最终目录还包含元数据和报告。

针织案例使用已有实测参考和计算模型，未另行实织。两种印刷工具检查 PDF、SVG 的标称尺寸及实际栅格化结果，未在实体打印机上量取纸件。录音验证覆盖解码、实时播放器回调与分轨重建，执行机没有可用的物理扬声器。研究结果的适用范围写在各自的预注册方案与实验条件中。

[立项与候选比较](CANDIDATES.md) · [开工检查](START.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-c79237b0b4) · [仓库总目录](../../catalog/README.md)
