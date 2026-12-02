# 批次交付报告 · 20261201-003cd6c1

16 个登记槽位均达到 V3，覆盖七类作品。四项探索有方法、来源和独立复现三名评审，另外十二项各有一名独立评审。六项有可追溯的实际需求依据。每个项目的 README 给出从项目目录运行的步骤、对标来源和适用范围。

**优先体验**　想先玩一局，可从 Last Shutter 比较同一手牌的两种最优选择；想直接看成品，可打开 Knot Reliquary 的 A4 低墨版并从箭头循线；想看一项可能推翻直觉的实验，可查看 Gesture Folio 的逐类别结果，观察纠错在其他人身上的收益与误接受。

| 槽位 / 源码与使用说明 | 类别 | 可以做什么 | 实测证据 | 评审版本 |
| --- | --- | --- | --- | --- |
| P01 · [Shocklane](../../../shocklane--003c--p01/) | 工程与科研 | 改变观测时刻，观察数值交通激波的扩散 | 60 组观测频次与激波位置对照；独立模板所得比值最大偏差 1.69×10⁻¹⁴。 [产物](../../../shocklane--003c--p01/evidence/cadence.csv) | [V3 已完成](reviews/P01-final.md) · [源码 92653a8](https://github.com/juglanshutao-sudo/codex-random/commit/92653a80161ed06399c5c1274def445798763f4f) |
| P02 · [Windowbench](../../../windowbench--003c--p02/) | 工程与科研 | 固定采样预算，比较不同窗函数的测幅与分辨率 | 双音频率平移半个补零频谱格后，1,944 个判断中 9 个改变；另复算 3,456 个加噪及空白读数。 [产物](../../../windowbench--003c--p02/results/challenge/noise_summary.csv) | [V3 已完成](reviews/P02-final.md) · [源码 c89f5a2](https://github.com/juglanshutao-sudo/codex-random/commit/c89f5a2a4036a2170fc91d4ec2dc81167907ccc6) |
| P03 · [Torus Seeds](../../../torus-seeds--003c--p03/) | 工程与科研 | 在周期域对比两种几何撒点方法 | 576 组点云的最大空圆见证；改变 Bridson 算法每个活跃点允许的尝试次数，最高预算下的点数差从 +1.94 转为 −2.25。 [产物](../../../torus-seeds--003c--p03/evidence/coverage/cover_summary.csv) | [V3 已完成](reviews/P03-final.md) · [源码 7382ca2](https://github.com/juglanshutao-sudo/codex-random/commit/7382ca2a4e21c4ffb8d20e7a5c9e5c900c5e1aac) |
| P04 · [Changeover](../../../changeover--003c--p04/) | 工程与科研 | 求含换型约束的精确作业链并检验修复策略 | 144 个排程中找到 276 个同收益候选；调整并列取舍，11 个实例得到更高的可行修复收益。 [产物](../../../changeover--003c--p04/evidence/ties/improved_witnesses.json) | [V3 已完成](reviews/P04-final.md) · [源码 693fb91](https://github.com/juglanshutao-sudo/codex-random/commit/693fb910e3f45fe96449ce49b92bd67871d4537a) |
| P05 · [Binround](../../../binround--003c--p05/) | 实用软件 | 根据库位、预留和整包订量计算补货 | 整包采购单可与原始快照对账；乱序单据复验仍检出 0.000001 单位的日终缺口。 [产物](../../../binround--003c--p05/examples/audit.json) | [V3 已完成](reviews/P05-final.md) · [源码 cc6aa85](https://github.com/juglanshutao-sudo/codex-random/commit/cc6aa85ed277a75cbe93efeff2a6d758b09c7cab) |
| P06 · [Specimen Radius](../../../specimen-radius--003c--p06/) | 实用软件 | 用球面距离和定位不确定度筛查标本坐标 | 4 条 NHMUK 公开化石记录因缺少定位精度进入人工复核；12,000 行表格并发修改时拒绝发布部分结果。 [产物](../../../specimen-radius--003c--p06/examples/nhm-fossils/SOURCE.md) | [V3 已完成](reviews/P06-final.md) · [源码 d1a329d](https://github.com/juglanshutao-sudo/codex-random/commit/d1a329d5363c1fdf06362dc2620dcd3ea8a43030) |
| P07 · [Crate AIs](../../../crate-ais--003c--p07/) | 实用软件 | 核对多张标签的 GS1 字段和来源 | 合并同一托盘的多条 GS1 扫码不重复累计数量，矛盾的托盘号和箱数能定位到各自的扫描位置。 [产物](../../../crate-ais--003c--p07/examples/mixed-pallet-errors.json) | [V3 已完成](reviews/P07-final.md) · [源码 704b62e](https://github.com/juglanshutao-sudo/codex-random/commit/704b62e1a88157e0c4544e9eb5cf4460e59c7c67) |
| P08 · [Gesture Folio](../../../gesture-folio--003c--p08/) | AI 工作流 | 训练离线单笔词表，保留拒识、纠正与重训记录 | 单笔纠错在另外三人的 1,440 笔上净增 23 次正确接受，同时新增 3 次陌生手势误接受。 [产物](../../../gesture-folio--003c--p08/evidence/uw-transfer.json) | [V3 已完成](reviews/P08-final.md) · [源码 f91488e](https://github.com/juglanshutao-sudo/codex-random/commit/f91488ed94045a353d56ef76b37bb49c3c8346fe) |
| P09 · [Last Shutter](../../../last-shutter--003c--p09/) | 游戏 | 用同一骰点比较低分和全关两种目标 | 穷尽 512 个局面，找到 52 个两种策略严格分歧的局面与骰点组合；两标签页同时游戏可恢复。 [产物](../../../last-shutter--003c--p09/evidence/finish-desktop.png) | [V3 已完成](reviews/P09-final.md) · [源码 d434c6c](https://github.com/juglanshutao-sudo/codex-random/commit/d434c6c4eae85475aefe49cf935ca1eef5c47eaf) |
| P10 · [Knot Reliquary](../../../knot-reliquary--003c--p10/) | 视觉艺术 | 追踪每股穿越顺序，制作低墨结饰印版 | 低墨版在两组共 214 个交叉处检查上下穿越；样例平均灰度暗度由 49.47% 降至 4.68%。 [产物](../../../knot-reliquary--003c--p10/examples/orchid/plate-ink.pdf) | [V3 已完成](reviews/P10-final.md) · [源码 c1de7a4](https://github.com/juglanshutao-sudo/codex-random/commit/c1de7a40f0b1ac47c85760c0ac4e6964db7dfd0c) |
| P11 · [Tunnel Folio](../../../tunnel-folio--003c--p11/) | 创作工具 | 把多层剪影和非等距纸风琴折架制成图纸 | 给层板和两侧折架制版；严格模式能标出 29,990 条抽样射线中的一条漏景。 [产物](../../../tunnel-folio--003c--p11/demo/print-kit.pdf) | [V3 已完成](reviews/P11-final.md) · [源码 dd4234f](https://github.com/juglanshutao-sudo/codex-random/commit/dd4234fb2fdfdabdf7cec7e6930cf671c78423b5) |
| P12 · [Nibble Ledger](../../../nibble-ledger--003c--p12/) | 基础系统 | 在声明的字段布局上往返定长 COMP-3 记录 | 按半字节定位损坏，且公共参考的 535,680 个字段匹配，整份 13,392,000 字节原样重建。 [产物](../../../nibble-ledger--003c--p12/examples/damage.jsonl) | [V3 已完成](reviews/P12-final.md) · [源码 d948a1f](https://github.com/juglanshutao-sudo/codex-random/commit/d948a1f0428f0a9e8e608121e6ab6f6125a50635) |
| P13 · [Causal Post](../../../causal-post--003c--p13/) | 基础系统 | 逐副本验证乱序、前件释放和断点恢复 | 400 条逆序消息由 79,800 次朴素扫描降为 399 次依赖唤醒，最终交付顺序相同。 [产物](../../../causal-post--003c--p13/evidence/scaling.json) | [V3 已完成](reviews/P13-final.md) · [源码 4237a47](https://github.com/juglanshutao-sudo/codex-random/commit/4237a473f6e723e0d4a0350ed28947085ef2fd10) |
| P14 · [Marble Parish](../../../marble-parish--003c--p14/) | 游戏 | 通过跳子寻找指定终点并查验每种选择 | 五张棋盘经浏览器走完 50 跳；378 例小盘对照包含 14 个不变量一致而仍不可达的终局。 [产物](../../../marble-parish--003c--p14/evidence/gatehouse-puzzle.pdf) | [V3 已完成](reviews/P14-final.md) · [源码 b39ecca](https://github.com/juglanshutao-sudo/codex-random/commit/b39ecca40e4f227e8f53d54df53c16a5ae516938) |
| P15 · [Emberline](../../../emberline--003c--p15/) | 游戏 | 按风向布置隔离带并重玩历史分支 | 从同一存档重打一个决策，Alder 从 229 分的失败改为 325 分获胜，原局保留。 [产物](../../../emberline--003c--p15/evidence/alternate.png) | [V3 已完成](reviews/P15-final.md) · [源码 4a5cd37](https://github.com/juglanshutao-sudo/codex-random/commit/4a5cd377788b2239b881624bb0a20d6a37fb90f7) |
| P16 · [Heel Table](../../../heel-table--003c--p16/) | 工程与科研 | 求等排水横倾下的水线、浮心与平衡角 | 独立积分核对 260 行力臂；示例有一个局部稳定平衡点 +7.574413° 和两个不稳定点。 [产物](../../../heel-table--003c--p16/demo/chine/equilibria.json) | [V3 已完成](reviews/P16-final.md) · [源码 a44a0ce](https://github.com/juglanshutao-sudo/codex-random/commit/a44a0ce214b2def0361fa71ffb97ffd65178b28c) |

## 配额和分工

P01–P04 各自提出可反驳问题、规定基线并保留原始数据和反例。P05–P08、P11、P12 的实际需求分别来自库房补货排障、馆藏坐标质控、仓储扫码、手势控制的纠错流程、学校纸艺套件、以及大型机记录迁移。具体资料、观察与推断在各项目 README 中。P16 归入工程教学。

本批以一名主智能体协调 16 名实际项目负责人。并发上限为 7，含主智能体，开发、交叉检查与修正按空槽分波。四项探索的三个独立角色分别为 review_method、review_sources、review_reproduce；review_practical 审 P05–P08，review_visual 审 P09–P11、P14、P15，review_systems 审 P12、P13、P16。合计 24 个逐项目独立评审任务；主智能体也参与跨项目修正与集成。另派 release_check 从项目入口复跑整批。每份报告都说明了实际看到或运行的内容。[全部独立审查](reviews/) · [发布复跑](release-check.md)

## 环境和实测范围

Linux x86-64、CPython 3.12.14、Node 24、系统 Chromium 156。图形、数值和印刷项目按需使用 NumPy/SciPy、Matplotlib、Inkscape、Poppler 等工具。三款游戏经过实际 Chromium 操作和移动视口检查。纸艺和版画完成数字出图及栅格验证，实体装配和实际耗墨量尚未测量。Heel Table 验证的是二维密封棱柱剖面的静水模型。公开手势、化石和大型机样本的来源与授权说明保存在对应项目；性能与准确率都受已记录工作负载约束。

## 登记、源码与索引

本批在共同登记分支取得序号 658–673。仓库总索引沿用现有生成器，按默认分支全部元数据重建。验收脚本可在完整 Git 检出运行 `python3 _lab/batches/20261201-003cd6c1/verify.py --source --catalog`。它核对 16 项身份、目录、体验和评审链接，并将实现、样例和实验文件与逐项目被审版本比较。README 的交付导航和 project.json 状态在复验后统一补录。

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-003cd6c1) · [选题和避重](selection.md) · [批次展示](README.md) · [全库索引](../../catalog/README.md) · [远端交付回执](receipt.md)
