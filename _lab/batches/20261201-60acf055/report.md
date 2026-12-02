# 批次 20261201-60acf055

本批从 main 的 36bfbe02 启动，读取根目录说明书 v3 第 0–15 节、设计分支及附录 A、C。当前执行主机 Linux x86_64，使用 Python、GCC、Go、Node、FFmpeg、Chromium，未使用外部付费服务或实物。初始 checkout 与索引干净，根目录没有 AGENTS.md。唯一局部说明位于其他团队的独立项目目录。

[立项与备选记录](proposals.json) 保存输入输出、困难、验证方法和参照。共同登记分支为 lab/coordination，工作分支为 lab/20261201-60acf055。五个筹备任务分别调研科学、需求、创作、系统与历史目录。宿主并发上限为主智能体加六个子任务，各项目负责人按波次独立工作。主智能体串行处理批次 Git 写入。

## 登记与验证进展

16 项均已在共同登记分支获得先后顺序。首次十二项见 `85ea44a`，补充四项见 `369d2f4`。跨团队撞题曾涉及 APNG 处置、VCD 驻留、定量时序约束与形式概念格，重选后均已远端回读核对。目录调研初次覆盖 63 个历史作品，整合时从最新 main 的规范元数据重建公共索引。

当前 9/16 项已完成研发与独立复验，其中探索 4/4，需求 4/4。当前有 8 项已回读主分支并取得[交付回执](delivery.json)。完整测试与缺陷复验见[评审](reviews/)，各次被审版本见[回执](receipts/)。

| 槽位 | 项目与源码 | 类别 | 主要操作 | 状态 | 证据 |
|---|---|---|---|---|---|
| P01 | [Spin Window · 有限伊辛环的热化窗口](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/spin-window--60acf055--p01/) | F | 指定自旋数、温度、初态与观测时长，比较随机单点 Metropolis 和热浴链的逐步收敛。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/spin-window--60acf055--p01/evidence/readings.png) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/spin-window--60acf055--p01/REVIEW.md) |
| P02 | [截止线前，要重启吗？](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/restart-horizon--60acf055--p02/) | F | 输入有限离散运行时间概率表、截止时刻和重启代价，对照从不重启、固定截断、Luby 截断。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/restart-horizon--60acf055--p02/evidence/mixed.txt) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/restart-horizon--60acf055--p02/REVIEW.md) |
| P03 | [Crofton Gauge · 栅格周长量规](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/crofton-gauge--60acf055--p03/) | F | 选圆、椭圆或矩形，设像素尺寸、角度和网格相位，对比逐边计数与二向、四向 Crofton。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/crofton-gauge--60acf055--p03/evidence/v3-cli.txt) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/crofton-gauge--60acf055--p03/REVIEW.md) |
| P04 | [报警游程实验室](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/alarm-runlength--60acf055--p04/) | F | 设基线缺陷率、变化幅值、持续长度、阈值，查看积累分数和连续异常规则在期限内报警的概率。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/alarm-runlength--60acf055--p04/evidence/study/grid.csv) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/alarm-runlength--60acf055--p04/REVIEW.md) |
| P05 | [Epoch Ribbon · 测站历元覆盖审计](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/epoch-ribbon--60acf055--p05/) | C | 输入观测文件、名义采样周期及可选计划窗口，导出逐段观测覆盖和缺测区间。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/epoch-ribbon--60acf055--p05/evidence/cli.txt) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/epoch-ribbon--60acf055--p05/REVIEW.md) |
| P06 | [井旁气压补偿 · Wellhead Compass](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/wellhead-compass--60acf055--p06/) | C | 为两份 CSV 指定时间和压力列、原始单位、最大可插值间隔及水密度，导出补偿后的水柱及缺测理由。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/wellhead-compass--60acf055--p06/evidence/demo/heads.csv) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/wellhead-compass--60acf055--p06/REVIEW.md) |
| P07 | [量雨罐账本 · Catch-can Ledger](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/catchcan-ledger--60acf055--p07/) | C | 按分区导入接水罐编号、容积、罐口面积与试灌时间，查看最低四分之一或最低一半样本，比较分区及预设水深所需运行时间。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/catchcan-ledger--60acf055--p07/evidence/nursery.zip) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/catchcan-ledger--60acf055--p07/REVIEW.md) |
| P08 | [Strata Witness · 地层关系复核台](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/strata-witness--60acf055--p08/) | C | 读取层位编号及带出处的早于、晚于、明确等同记录，定位矛盾并在可靠部分导出简化矩阵和证据链。 | 已合入 main，远端已核对 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/strata-witness--60acf055--p08/evidence/cli-v3.txt) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/strata-witness--60acf055--p08/REVIEW.md) |
| P09 | [押色 · Carbon Escrow](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/carbon-escrow--60acf055--p09/) | B | 每轮看公开版单，各自暗选一张未用的竞价牌，同时翻开。胜者可收下版值，或把这版放上晒架，预测下一轮赢家以赚取倍值，也可能把版送给对手。 | V3 待复验 | [快照](receipts/V3-P09.json) |
| P10 | [缝光乐团 · Slit Orchestra](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/slit-orchestra--60acf055--p10/) | A | 听完整作品，查看每个乐章的声轨图；在一段可编辑的实际图轨上抹去、加宽或替换图形，再通过读片器听出变化。 | V1 审查中 | [快照](receipts/V1-P10.json) |
| P11 | [打烊之前的两张嘴](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/two-mouths-at-closing--60acf055--p11/) | A | 两名读者可读自己的分谱，依靠听得见的提示会合；也可按总谱依次读左栏、右栏或按时间读整场，选择一处预写的节奏变奏。 | V3 待复验 | [快照](receipts/V3-P11.json) |
| P12 | [灯芯账 · Candle Invoice](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/candle-invoice--60acf055--p12/) | B | 每夜掷两骰，决定哪一颗推进燃线，另一颗加入蜡库。决定立刻交一项订单，或把库存押到下一夜让它继续熔损。 | V3 待复验 | [快照](receipts/V3-P12.json) |
| P13 | [Binder Trace · 自由变量去了哪里？](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/binder-trace--60acf055--p13/) | G | 输入含开项的 λ 项，选择最左最外或最左最内 β 约简，在给定步数内逐步回放，检查两项 α 等价。 | V3 待复验 | [快照](receipts/V3-P13.json) |
| P14 | [Shannon Ledger · 布尔模型账本](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/shannon-ledger--60acf055--p14/) | G | 给两份公式和显式变量全集，选取顺序后比较等价性，重排变量，再核对反例和真值赋值总数。 | 研发通过 | [演示](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/shannon-ledger--60acf055--p14/evidence/replay-v3.txt) · [复验](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/shannon-ledger--60acf055--p14/REVIEW.md) |
| P15 | [Lift Pyramid · 可逆整数图像金字塔](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/lift-pyramid--60acf055--p15/) | G | 分解奇偶尺寸的灰度矩阵，查看四子带，重新合成；选择丢弃高频子带时测量逐像素误差。 | V3 待复验 | [快照](receipts/V3-P15.json) |
| P16 | [半边验面台 · Hemisphere Topology](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-60acf055/hemisphere-topology--60acf055--p16/) | G | 读入有索引的多边形面或 OBJ 面集，查看每个连通分量的边界圈、可定向性和欧拉示性数，按面编号复查异常。 | V1 审查中 | [快照](receipts/V1-P16.json) |

## 复原

在工作分支查阅本表、立项与快照记录，并核对协调分支的 `registry/20261201-60acf055/`。恢复同一批次与槽位，先复现尚未关闭的评审发现。可从回执的提交与项目树还原相应版本。

