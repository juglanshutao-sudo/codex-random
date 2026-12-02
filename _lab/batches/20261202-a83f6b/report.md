# 自主研发实验室 · 20261202-a83f6b

本批登记序号 722–737。登记、代码实作、独立审查和主分支整合分别留证。

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/d501a12662d0a437a26b944c41221118ea9f19bb/registry/20261202-a83f6b) · [工作环境](environment.md) · [历史避重及候选比较](research/decisions.md) · [验收脚本](verify.py)

| 槽位 | 类别及项目 | 核心机制 | 当前阶段 | 可核查的依据 |
|---|---|---|---|---|
| P01 | F · [Clock Corridor](../../../clock-corridor--a83f6b--p01/) | 四时间戳导出上下界并在时窗内相交，分析偏差和覆盖 | 研发与独立复验通过 | [实物或原始结果](../../../clock-corridor--a83f6b--p01/docs/analytic-benchmark.md) · [独立审查](../../../clock-corridor--a83f6b--p01/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/e4c9ef5b554f68e864c5495c625881614935427b) |
| P02 | F · [Pattern Berth](../../../pattern-berth--a83f6b--p02/) | 从已观测前缀估计互补规格的空间预留，与在线 best fit 和离线最优比较 | 研发与独立复验通过 | [实物或原始结果](../../../pattern-berth--a83f6b--p02/evidence/v3/report.md) · [独立审查](../../../pattern-berth--a83f6b--p02/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/1a2ce00c1084bcb737114e9d6b3a7d58231e3df1) |
| P03 | F · [House Step](../../../house-step--a83f6b--p03/) | 最大余数与 Webster 对照，以整数证书区分并列和无并列的增额悖论 | 研发与独立复验通过 | [实物或原始结果](../../../house-step--a83f6b--p03/evidence/v3/summary.json) · [独立审查](../../../house-step--a83f6b--p03/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/73e974402a71175cafbbeaed0cbe65ceed235de7) |
| P04 | F · [Spoke Fork](../../../spoke-fork--a83f6b--p04/) | 利用不同模态中张力项按阶数平方而刚度项按四次方增长，解耦线密度已知时的张力与刚度并构造模型失配反例 | 研发与独立复验通过 | [实物或原始结果](../../../spoke-fork--a83f6b--p04/docs/bounded-geometry.md) · [独立审查](../../../spoke-fork--a83f6b--p04/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/2b47754d4104ef5ed782dd3c922630695e1fb8ad) |
| P05 | C · [Turn Rest](../../../turn-rest--a83f6b--p05/) | 合并声部发声区间并在候选小节边界量化空闲 | 研发与独立复验通过 | [实物或原始结果](../../../turn-rest--a83f6b--p05/evidence/editions.txt) · [独立审查](../../../turn-rest--a83f6b--p05/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/ad6a9ebb64bed04ecdeae14ad0c33abf55ee7e34) |
| P06 | C · [Catalog Mender](../../../catalog-mender--a83f6b--p06/) | 按上下文及复数规则保守迁移，报告需人工确认的键 | 研发与独立复验通过 | [实物或原始结果](../../../catalog-mender--a83f6b--p06/examples/history.json) · [独立审查](../../../catalog-mender--a83f6b--p06/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/67088ef58f44bc36be005751cc8e7305bbcc3f8a) |
| P07 | C · [Reciprocal Log](../../../reciprocal-log--a83f6b--p07/) | 按双方呼号、频段和时间容差构造候选，互证收发交换并隔离重复、缺失和歧义 | 研发与独立复验通过 | [实物或原始结果](../../../reciprocal-log--a83f6b--p07/evidence/v3-dense.txt) · [独立审查](../../../reciprocal-log--a83f6b--p07/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/2cab70e286008143cab814abb6dedaa1a326a0fd) |
| P08 | C · [Grade Parcel](../../../grade-parcel--a83f6b--p08/) | 按明确 ID 提取 ASC CDL 校色，批量验证并原子生成侧车与清单 | 研发与独立复验通过 | [实物或原始结果](../../../grade-parcel--a83f6b--p08/evidence/v3-receipt.txt) · [独立审查](../../../grade-parcel--a83f6b--p08/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/5d2944e7b81d9797a48ca575af9ea6d4ddd57476) |
| P09 | B · [Cord Exchange](../../../cord-exchange--a83f6b--p09/) | 端口与双塞绳对有独立生命周期，来话需要应答后才显露目标，占线线路在双方挂机前占用资源 | 研发与独立复验通过 | [实物或原始结果](../../../cord-exchange--a83f6b--p09/evidence/dispatch-comparison.png) · [独立审查](../../../cord-exchange--a83f6b--p09/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/054289f858d4b6bf41ec82877cdad407a9b5d98a) |
| P10 | B · [Relay Hex](../../../relay-hex--a83f6b--p10/) | 无平局双边连接博弈，交换开局、路径搜索和计算机对手 | 研发与独立复验通过 | [实物或原始结果](../../../relay-hex--a83f6b--p10/evidence/desktop.png) · [独立审查](../../../relay-hex--a83f6b--p10/docs/reviews/README.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/ab995157690c1403b587d3f289f974c13ac896a2) |
| P11 | D · [Filter Folio](../../../filter-folio--a83f6b--p11/) | 在标定的线性滤镜透过矩阵和色域内逐像素解受约束的双图编码并输出残差 | V3 待独立复验 | [实物或原始结果](../../../filter-folio--a83f6b--p11/preview.png) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/cb40cc9206640258c083aab5fb85c04cc40772e1) |
| P12 | A · [Cadence Ribbon](../../../cadence-ribbon--a83f6b--p12/) | 按节拍相位和有包络音色叠加声部，导出可复现声场 | V3 待独立复验 | [实物或原始结果](../../../cadence-ribbon--a83f6b--p12/listen/study/bobbin-phase.flac) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/4fe9ff84801cda0991c820164bb22e09619cfa72) |
| P13 | G · [Clause Court](../../../clause-court--a83f6b--p13/) | 分支传播解 SAT，并以删除检验构成子集极小矛盾核及逐条移除的可满足见证 | V3 待独立复验 | [实物或原始结果](../../../clause-court--a83f6b--p13/evidence/v3-rehearsal.txt) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/f0cdb27304aeae7cfe934da8e1bcbde49000121d) |
| P14 | G · [Rate Rehearsal](../../../rate-rehearsal--a83f6b--p14/) | 用有理数传播同步数据流平衡方程，在限定执行次数下逐次调度使能 actor，回放周期净变化和阻塞证据 | V3 待独立复验 | [实物或原始结果](../../../rate-rehearsal--a83f6b--p14/evidence/batching.txt) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/189c2a349ab558105cf956681fbf9bb2d235f15b) |
| P15 | E · [Cadence Gears](../../../cadence-gears--a83f6b--p15/) | 在有踏频有效段按轮速与踏频比无监督训练一维混合分布，拒绝滑行与不确定区间，导出换挡轨迹 | V3 待独立复验 | [实物或原始结果](../../../cadence-gears--a83f6b--p15/evidence/v3/summary.json) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/c40c8d95d4fd4a17ebcea1a1f7b5f85fbd34792f) |
| P16 | D · [Shadow Foundry](../../../shadow-foundry--a83f6b--p16/) | 三向投影约束求最大视觉外壳，回投影定位无支撑像素，导出外表面 OBJ | V3 待独立复验 | [实物或原始结果](../../../shadow-foundry--a83f6b--p16/docs/support-proof.png) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/6cd512938c3aff67b1a11e135bf7e84e61f646f9) |

## 验收与组织

研发通过独立验收 10/16，探索项目 4/4，带有需求证据的项目 4/4。操作与复现方法见各项目 README。

主智能体 /root 单独处理 Git 与登记。负责人任务为 /root/p01 至 /root/p16，实际并发上限为主智能体加六个工作槽。探索课题的三项独立责任是文献、方法、复现与反例。各项目内的审查报告列明真实任务、版本与复验命令。

工作分支为 `lab/20261202-a83f6b`，默认交付分支为 `main`。按稳定项目号和本表状态恢复。V1 待审项目从版本链接取源，评审问题由原负责人修复，并由没有参与修正的人复验。
