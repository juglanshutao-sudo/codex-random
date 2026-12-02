# 自主研发实验室 · 20261202-d5305138

## 从这里开始

本批有 **16 个独立项目**，由 16 位不同负责人完成。当前固定领域终审通过 **16/16**；完成远端交付并记录回读的项目为 **16/16**。研究项目各有 A、B、C 三份独立评审。

下方图像均为实际运行、计算或渲染所得。源码、输入、失败案例、原始结果和评审脚本可从每项入口继续查看。原始 README 或历史报告中的阶段状态保留当时事实；当前状态以项目元数据、最终评审和批次交付回执为准。

[完整交付说明](release-notes.md) · [原人最终发布审计](release-audit/FINAL-9C3BD8.md) · [交付闭环终核](release-audit/CLOSURE-1DB992.md) · [成果载荷回读](delivery/main-payload-readback.json) · [16/16交付状态回读](delivery/bookkeeping-readback.json) · [记账独立复核](release-audit/BOOKKEEPING-4342.md) · [完成登记回读](delivery/coordination-complete-readback.json) · [首次认领回执](coordination-receipt.json) · [阶段与验证记录](state.json) · [原始批次计划](plan.md)

| 槽位 | 项目 / 版本 | 核心机制 | 最终领域评审 |
|---|---|---|---|
| P01 | [桥路比值量测](../../../bridge-ratio--d5305138--p01/README.md) / 3.0.0 | 由公共潜变量构造相关有界分压反演；完整协方差 GUM、自适应分位区间与独立概率参考；增加相关增益/偏置校准和精确公共增益抵消 | 通过 |
| P02 | [平方根观测器](../../../sqrt-observer--d5305138--p02/README.md) / 3.0 | QR 平方根、Joseph 与减法协方差滤波使用相同观测；以实际存储模型的高精度后验分离输入表示误差和递推误差，保留无效先验边界 | 通过 |
| P03 | [闭链约束台](../../../constraint-rig--d5305138--p03/README.md) / 3.0 | 带物理有符号时钟的三子步 RATTLE 组合、普通 RATTLE 与双投影 RK4；独立约化动力学分离几何残差、轨迹误差和实际失败工作 | 通过 |
| P04 | [奇异位形走线](../../../singularity-route--d5305138--p04/README.md) / 3.0 | 平面 3R 机械臂的公平校准阻尼对照；在非零误差且局部响应停滞时，以同一有限预算搜索零空间方向并按真实正运动学下降接受 | 通过 |
| P05 | [周转器材台](../../../asset-turn--d5305138--p05/README.md) / 3.0.0 | 按固定套件成员合并含清洁时长的禁止开始区间，解释共同空档；版本化计划与采纳事务重新核对真实借还、维修、逾期和候补状态 | 通过 |
| P06 | [班表修复器](../../../roster-repair--d5305138--p06/README.md) / V3 | 严格先最少改动、再最小平方负荷的班表修复；前缀资格与每日容量检查、可保留承诺上界和受容量限制的凸工作量松弛用于安全剪枝 | 通过 |
| P07 | [孔板排布册](../../../plate-layout--d5305138--p07/README.md) / 1.1.1 | 真实孔位图的双色分量方向构造与通用有界计数 CSP，结合可回退支持 bitset、残余行列容量传播和软平衡交换；冻结初始见证并独立逐孔核验 | 通过 |
| P08 | [夹持力域工作台](../../../wrench-fixture--d5305138--p08/README.md) / 1.1.1 | 二维有限摩擦接触力矩截面；精确有理标量对偶与可行分配相等证据构成支持最优证书，自适应内外多边形和独立标准库重放；极端数值使用紧向上平方根和单位缩放 | 通过 |
| P09 | [有序信使](../../../window-courier--d5305138--p09/README.md) / 1.1.0 | 有限 epoch/seq Selective Repeat 真实字节传输；用完整 wire 字节及出现次数绑定干预，实际重执行缩减固定输入/配置/精确错误的见证，并复核单删除邻域 1-minimal | 通过 |
| P10 | [借用路径镜](../../../borrow-lens--d5305138--p10/README.md) / 1.1.0 | 自定义所有权 IR 上的 CFG 活跃性与 may 固定点，独立具体解释器交叉核验；新增最短 syntactic future-use 路径，严格区分静态解释与可执行错误见证 | 通过 |
| P11 | [内容边界快照](../../../boundary-vault--d5305138--p11/README.md) / 1.1.0 | C++ FastCDC 与不可变内容寻址，逐块及整文件验证后原子发布恢复目录；全图可达性审计和排他锁下显式残留清理，旧计划或损坏项阻止删除 | 通过 |
| P12 | [并发历史证词](../../../history-witness--d5305138--p12/README.md) / 1.1.0 | 事件时刻 JSON 值快照、实时偏序下的线性化状态搜索和独立证人重放；在显式历史绑定依赖下删除传递闭包，重新执行验证所声明的局部最小性 | 通过 |
| P13 | [闭馆之后](../../../shutterwatch--d5305138--p13/README.md) / 1.1.0 | 原创八关终端潜行战役；局部视锥/照明/材质声音产生证据，报告者调查、同伴守外围，原证据年龄驱动改岗和失效，保存与回放绑定规则版本 | 通过 |
| P14 | [纸偶动作谱](../../../pinjoint-score--d5305138--p14/README.md) / 1.1.0 | 可复用标准化任务空间动作片段，按层重定时/替换/叠加/渐变/保持，明确接触所有权后约束刚性 IK；自包含计划在相容骨架之间复用并精确导出重放 | 通过 |
| P15 | [拆榫工坊](../../../interlock-forge--d5305138--p15/README.md) / 1.1.0 | 编辑连通体素拼件，保存完整 FIFO/visited/父链/当前候选和 pending 准入，跨进程累积工作恢复轴向群组 BFS；独立连续扫掠与逆装配后导出整件侵蚀制造网格 | 通过 |
| P16 | [潮痕三联](../../../vorticity-triptych--d5305138--p16/README.md) / 3.0.0 | 事件谱驱动二维 MAC 不可压流场和三章影像；同一流场上以共享面 FCT、增益/损失限制及 SSP RK2 守恒输运染料，对照 bounded MacCormack，逐帧独立质量账本与完整配对检查点 | 通过 |

## P01 · 桥路比值量测

由公共潜变量构造相关有界分压反演；完整协方差 GUM、自适应分位区间与独立概率参考；增加相关增益/偏置校准和精确公共增益抵消

版本：**3.0.0** · 类别：**F** · 领域终审：**通过**。

![桥路比值量测 的实际输出](../../../bridge-ratio--d5305138--p01/evidence/study/map.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd bridge-ratio--d5305138--p01
python3 -m bridge_ratio calibration examples/affine-calibration.json --out calibration-run
```

[说明与安装](../../../bridge-ratio--d5305138--p01/README.md) · [项目当前事实](../../../bridge-ratio--d5305138--p01/project.json) · [迭代记录](../../../bridge-ratio--d5305138--p01/docs/iterations.md) · [负责人报告](../../../bridge-ratio--d5305138--p01/docs/owner-report.md) · [实际演示 / 成果](../../../bridge-ratio--d5305138--p01/evidence/study/map.png)

- [独立评审 /root/research_a](../../../bridge-ratio--d5305138--p01/docs/reviews/research-a-v3.md)：`pass`；[机器可读报告](../../../bridge-ratio--d5305138--p01/docs/reviews/research-a-v3.json)。
- [独立评审 /root/research_b](../../../bridge-ratio--d5305138--p01/docs/reviews/research-b-v3.md)：`pass`；[机器可读报告](../../../bridge-ratio--d5305138--p01/docs/reviews/research-b-v3.json)。
- [独立评审 /root/research_c](../../../bridge-ratio--d5305138--p01/docs/reviews/research-c-v3.md)：`pass`；[机器可读报告](../../../bridge-ratio--d5305138--p01/docs/reviews/research-c-v3.json)。

### 结果边界与保留的负结果

- 六格达到抽样上限，H1 见证中编号为 3、8 的格点也未满足端点精度；区间概率质量与端点收敛分开陈述。
- 精确公共增益相消不表示实际仪器已校准；重建后的校准协议明确已知此前结果，不称盲预注册。

## P02 · 平方根观测器

QR 平方根、Joseph 与减法协方差滤波使用相同观测；以实际存储模型的高精度后验分离输入表示误差和递推误差，保留无效先验边界

版本：**3.0** · 类别：**F** · 领域终审：**通过**。

![平方根观测器 的实际输出](../../../sqrt-observer--d5305138--p02/evidence/study/errors.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd sqrt-observer--d5305138--p02
python3 -m sqrt_observer attribution --out attribution-run
```

[说明与安装](../../../sqrt-observer--d5305138--p02/README.md) · [项目当前事实](../../../sqrt-observer--d5305138--p02/project.json) · [迭代记录](../../../sqrt-observer--d5305138--p02/docs/iterations.md) · [负责人报告](../../../sqrt-observer--d5305138--p02/docs/owner-report.md) · [实际演示 / 成果](../../../sqrt-observer--d5305138--p02/evidence/study/errors.png)

- [独立评审 /root/research_a](../../../sqrt-observer--d5305138--p02/docs/reviews/research-a-v3.md)：`pass`；[机器可读报告](../../../sqrt-observer--d5305138--p02/docs/reviews/research-a-v3.json)。
- [独立评审 /root/research_b](../../../sqrt-observer--d5305138--p02/docs/reviews/research-b-v3.md)：`pass`；[机器可读报告](../../../sqrt-observer--d5305138--p02/docs/reviews/research-b-v3.json)。
- [独立评审 /root/research_c](../../../sqrt-observer--d5305138--p02/docs/reviews/research-c-v3.md)：`pass`；[机器可读报告](../../../sqrt-observer--d5305138--p02/docs/reviews/research-c-v3.json)。

### 结果边界与保留的负结果

- V1 H2 在冻结网格被反驳；归一化后重复的条件不算独立样本。
- 共同可精确表示模型中 Joseph 协方差中位误差 6.894e-8 小于 QR 的 7.803e-8。
- float32 致稠密初始协方差不定时仍保留总误差，但 96 行不提供不存在的高斯模型归因。

## P03 · 闭链约束台

带物理有符号时钟的三子步 RATTLE 组合、普通 RATTLE 与双投影 RK4；独立约化动力学分离几何残差、轨迹误差和实际失败工作

版本：**3.0** · 类别：**F** · 领域终审：**通过**。

![闭链约束台 的实际输出](../../../constraint-rig--d5305138--p03/evidence/composition/convergence.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd constraint-rig--d5305138--p03
python3 -m constraint_rig simulate examples/rig.json --method triple --out composed-run
```

[说明与安装](../../../constraint-rig--d5305138--p03/README.md) · [项目当前事实](../../../constraint-rig--d5305138--p03/project.json) · [迭代记录](../../../constraint-rig--d5305138--p03/docs/iterations.md) · [负责人报告](../../../constraint-rig--d5305138--p03/docs/owner-report.md) · [实际演示 / 成果](../../../constraint-rig--d5305138--p03/evidence/composed-motion.gif)

- [独立评审 /root/research_a](../../../constraint-rig--d5305138--p03/docs/reviews/research-a-v3.md)：`pass`；[机器可读报告](../../../constraint-rig--d5305138--p03/docs/reviews/research-a-v3.json)。
- [独立评审 /root/research_b](../../../constraint-rig--d5305138--p03/docs/reviews/research-b-v3.md)：`pass`；[机器可读报告](../../../constraint-rig--d5305138--p03/docs/reviews/research-b-v3.json)。
- [独立评审 /root/research_c](../../../constraint-rig--d5305138--p03/docs/reviews/research-c-v3.md)：`pass`；[机器可读报告](../../../constraint-rig--d5305138--p03/docs/reviews/research-c-v3.json)。

### 结果边界与保留的负结果

- 12 个紧容差等力调用比较中，三子步均优于普通 RATTLE，但投影 RK4 的末端误差 12/12 更小。
- 松约束负支观察阶约 0.2255，九个近肘节尝试全部失败；不能把形式四阶当成通用精度保证。

## P04 · 奇异位形走线

平面 3R 机械臂的公平校准阻尼对照；在非零误差且局部响应停滞时，以同一有限预算搜索零空间方向并按真实正运动学下降接受

版本：**3.0** · 类别：**F** · 领域终审：**通过**。

![奇异位形走线 的实际输出](../../../singularity-route--d5305138--p04/evidence/escape/radial.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd singularity-route--d5305138--p04
python3 -m singularity_route escape-study --out escape-run
```

[说明与安装](../../../singularity-route--d5305138--p04/README.md) · [项目当前事实](../../../singularity-route--d5305138--p04/project.json) · [迭代记录](../../../singularity-route--d5305138--p04/docs/iterations.md) · [负责人报告](../../../singularity-route--d5305138--p04/docs/owner-report.md) · [实际演示 / 成果](../../../singularity-route--d5305138--p04/evidence/demo/replay.svg)

- [独立评审 /root/research_a](../../../singularity-route--d5305138--p04/docs/reviews/research-a-v3.md)：`pass`；[机器可读报告](../../../singularity-route--d5305138--p04/docs/reviews/research-a-v3.json)。
- [独立评审 /root/research_b](../../../singularity-route--d5305138--p04/docs/reviews/research-b-v3.md)：`pass`；[机器可读报告](../../../singularity-route--d5305138--p04/docs/reviews/research-b-v3.json)。
- [独立评审 /root/research_c](../../../singularity-route--d5305138--p04/docs/reviews/research-c-v3.md)：`pass`；[机器可读报告](../../../singularity-route--d5305138--p04/docs/reviews/research-c-v3.json)。

### 结果边界与保留的负结果

- V1 H1 被反驳，远场 H2 相等发生在自适应阻尼未激活的条件。
- 成功轨迹仍有 56–58 mm 过冲和 32 rad/s² 加速度；独立可达微小内缩目标仍可耗尽 12 次预算而零接受。

## P05 · 周转器材台

按固定套件成员合并含清洁时长的禁止开始区间，解释共同空档；版本化计划与采纳事务重新核对真实借还、维修、逾期和候补状态

版本：**3.0.0** · 类别：**C** · 领域终审：**通过**。

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd asset-turn--d5305138--p05
python3 examples/planning.py
```

[说明与安装](../../../asset-turn--d5305138--p05/README.md) · [项目当前事实](../../../asset-turn--d5305138--p05/project.json) · [迭代记录](../../../asset-turn--d5305138--p05/docs/iterations.md) · [负责人报告](../../../asset-turn--d5305138--p05/docs/owner-report.md) · [实际演示 / 成果](../../../asset-turn--d5305138--p05/examples/planning.py)

- [独立评审 /root/review_ops](../../../asset-turn--d5305138--p05/docs/reviews/ops-v3.md)：`pass`；[机器可读报告](../../../asset-turn--d5305138--p05/docs/reviews/ops-v3.json)。

### 结果边界与保留的负结果

- 维修或逾期归还没有确定释放时刻时返回 unknown；命名计划是快照，不能占住未来时段。

## P06 · 班表修复器

严格先最少改动、再最小平方负荷的班表修复；前缀资格与每日容量检查、可保留承诺上界和受容量限制的凸工作量松弛用于安全剪枝

版本：**V3** · 类别：**C** · 领域终审：**通过**。

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd roster-repair--d5305138--p06
python3 cli.py solve examples/ten-day-repair.json repair10 --nodes 12000
```

[说明与安装](../../../roster-repair--d5305138--p06/README.md) · [项目当前事实](../../../roster-repair--d5305138--p06/project.json) · [迭代记录](../../../roster-repair--d5305138--p06/docs/iterations.md) · [负责人报告](../../../roster-repair--d5305138--p06/docs/owner-report.md) · [实际演示 / 成果](../../../roster-repair--d5305138--p06/evidence/v3/ten-day/brief.txt)

- [独立评审 /root/review_ops](../../../roster-repair--d5305138--p06/docs/reviews/ops-v3.md)：`pass`；[机器可读报告](../../../roster-repair--d5305138--p06/docs/reviews/ops-v3.json)。

### 结果边界与保留的负结果

- 独立复跑中简单缺勤例墙时由 0.178 ms 增至 0.622 ms；减少节点不保证所有输入更快。
- 62 个不可完成前缀未被松弛识别；预算不足带可行 incumbent 仍是 unknown。

## P07 · 孔板排布册

真实孔位图的双色分量方向构造与通用有界计数 CSP，结合可回退支持 bitset、残余行列容量传播和软平衡交换；冻结初始见证并独立逐孔核验

版本：**1.1.1** · 类别：**C** · 领域终审：**通过**。

![孔板排布册 的实际输出](../../../plate-layout--d5305138--p07/evidence/preview-384-detail.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd plate-layout--d5305138--p07
python3 -m plate_layout plan examples/kinase-96.json --seed 20261202 --out output/my-plate
```

[说明与安装](../../../plate-layout--d5305138--p07/README.md) · [项目当前事实](../../../plate-layout--d5305138--p07/project.json) · [迭代记录](../../../plate-layout--d5305138--p07/docs/iterations.md) · [负责人报告](../../../plate-layout--d5305138--p07/docs/owner-report.md) · [实际演示 / 成果](../../../plate-layout--d5305138--p07/examples/v3-refinement/print-original-96/plate.svg)

- [独立评审 /root/review_ops](../../../plate-layout--d5305138--p07/docs/reviews/ops-v3.md)：`pass`；[机器可读报告](../../../plate-layout--d5305138--p07/docs/reviews/ops-v3.json)。

### 结果边界与保留的负结果

- 满 384 孔四色紧行列上限存在独立合法见证，但三种子均耗尽约 5,000,000 工作单位，保留 unknown。
- 原 384 孔软目标由 0.17745989 变为 0.181124；硬可行初始化改进不等于每次软优化更优。

## P08 · 夹持力域工作台

二维有限摩擦接触力矩截面；精确有理标量对偶与可行分配相等证据构成支持最优证书，自适应内外多边形和独立标准库重放；极端数值使用紧向上平方根和单位缩放

版本：**1.1.1** · 类别：**C** · 领域终审：**通过**。

![夹持力域工作台 的实际输出](../../../wrench-fixture--d5305138--p08/v3/demo/edited/adaptive.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd wrench-fixture--d5305138--p08
python3 -m wrench_fixture refine examples/bench_fixture.json --case drilling --out output/my-force-slice --budget 32 --tolerance 0.05
```

[说明与安装](../../../wrench-fixture--d5305138--p08/README.md) · [项目当前事实](../../../wrench-fixture--d5305138--p08/project.json) · [迭代记录](../../../wrench-fixture--d5305138--p08/docs/iterations.md) · [负责人报告](../../../wrench-fixture--d5305138--p08/docs/owner-report.md) · [实际演示 / 成果](../../../wrench-fixture--d5305138--p08/v3/demo/edited/adaptive.png)

- [独立评审 /root/review_ops](../../../wrench-fixture--d5305138--p08/docs/reviews/ops-v3.md)：`pass`；[机器可读报告](../../../wrench-fixture--d5305138--p08/docs/reviews/ops-v3.json)。

### 结果边界与保留的负结果

- HiGHS status 0 的真实病态尺度候选支持与精确值相差约 480 N；成功标志和小残差不单独证明最优。
- 内集已完整时外界仍可能过松而保留 budget_exhausted；有理计算和重放显著增加成本。

## P09 · 有序信使

有限 epoch/seq Selective Repeat 真实字节传输；用完整 wire 字节及出现次数绑定干预，实际重执行缩减固定输入/配置/精确错误的见证，并复核单删除邻域 1-minimal

版本：**1.1.0** · 类别：**G** · 领域终审：**通过**。

![有序信使 的实际输出](../../../window-courier--d5305138--p09/evidence/v3/workflow/reduction-preview.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd window-courier--d5305138--p09
python3 -m window_courier simulate examples/payload.bin --output out/demo --faults examples/mixed-faults.json --seq-bits 2 --window 2 --chunk-size 16 --seed 7
```

[说明与安装](../../../window-courier--d5305138--p09/README.md) · [项目当前事实](../../../window-courier--d5305138--p09/project.json) · [迭代记录](../../../window-courier--d5305138--p09/docs/iterations.md) · [负责人报告](../../../window-courier--d5305138--p09/docs/owner-report.md) · [实际演示 / 成果](../../../window-courier--d5305138--p09/evidence/v3/workflow/reduction-preview.png)

- [独立评审 /root/review_systems](../../../window-courier--d5305138--p09/docs/reviews/systems-v3.md)：`pass`；[机器可读报告](../../../window-courier--d5305138--p09/docs/reviews/systems-v3.json)。

### 结果边界与保留的负结果

- 不安全 seq-only 可完成协议却错交字节或只交付 8/12 字节；该失败模式被明确保留用于比较。
- 存在真实 unknown 邻居时拒绝最小性主张；1-minimal 仅针对固定整项干预删除邻域。

## P10 · 借用路径镜

自定义所有权 IR 上的 CFG 活跃性与 may 固定点，独立具体解释器交叉核验；新增最短 syntactic future-use 路径，严格区分静态解释与可执行错误见证

版本：**1.1.0** · 类别：**G** · 领域终审：**通过**。

![借用路径镜 的实际输出](../../../borrow-lens--d5305138--p10/evidence/v3/loop-conflict.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd borrow-lens--d5305138--p10
python3 -m borrow_lens analyze examples/last_use.own --details
```

[说明与安装](../../../borrow-lens--d5305138--p10/README.md) · [项目当前事实](../../../borrow-lens--d5305138--p10/project.json) · [迭代记录](../../../borrow-lens--d5305138--p10/docs/iterations.md) · [负责人报告](../../../borrow-lens--d5305138--p10/docs/owner-report.md) · [实际演示 / 成果](../../../borrow-lens--d5305138--p10/evidence/v3/loop-conflict.png)

- [独立评审 /root/review_systems](../../../borrow-lens--d5305138--p10/docs/reviews/systems-v3.md)：`pass`；[机器可读报告](../../../borrow-lens--d5305138--p10/docs/reviews/systems-v3.json)。

### 结果边界与保留的负结果

- may-only 示例可以有 why-live 路径但没有具体错误 witness；静态合流失去分支相关性。
- 状态闭包安全不等于程序终止，预算不足不证明安全。

## P11 · 内容边界快照

C++ FastCDC 与不可变内容寻址，逐块及整文件验证后原子发布恢复目录；全图可达性审计和排他锁下显式残留清理，旧计划或损坏项阻止删除

版本：**1.1.0** · 类别：**G** · 领域终审：**通过**。

![内容边界快照 的实际输出](../../../boundary-vault--d5305138--p11/evidence/demo/boundaries.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd boundary-vault--d5305138--p11
make demo
```

[说明与安装](../../../boundary-vault--d5305138--p11/README.md) · [项目当前事实](../../../boundary-vault--d5305138--p11/project.json) · [迭代记录](../../../boundary-vault--d5305138--p11/docs/iterations.md) · [负责人报告](../../../boundary-vault--d5305138--p11/docs/owner-report.md) · [实际演示 / 成果](../../../boundary-vault--d5305138--p11/evidence/demo/boundaries.png)

- [独立评审 /root/review_systems](../../../boundary-vault--d5305138--p11/docs/reviews/systems-v3.md)：`pass`；[机器可读报告](../../../boundary-vault--d5305138--p11/docs/reviews/systems-v3.json)。

### 结果边界与保留的负结果

- 未知或损坏残留会阻止清理；recover 不重建丢失快照或修复损坏。
- 进程退出探针不等于物理断电，合作 flock 不防恶意同用户在最后检查与 unlink 间替换。

## P12 · 并发历史证词

事件时刻 JSON 值快照、实时偏序下的线性化状态搜索和独立证人重放；在显式历史绑定依赖下删除传递闭包，重新执行验证所声明的局部最小性

版本：**1.1.0** · 类别：**G** · 领域终审：**通过**。

![并发历史证词 的实际输出](../../../history-witness--d5305138--p12/artifacts/v3/closed.preview.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd history-witness--d5305138--p12
python3 -m history_witness check examples/pending-observed.jsonl --model cas-register --output run/result.json --witness run/witness.json --svg run/history.svg
```

[说明与安装](../../../history-witness--d5305138--p12/README.md) · [项目当前事实](../../../history-witness--d5305138--p12/project.json) · [迭代记录](../../../history-witness--d5305138--p12/docs/iterations.md) · [负责人报告](../../../history-witness--d5305138--p12/docs/owner-report.md) · [实际演示 / 成果](../../../history-witness--d5305138--p12/artifacts/pending-observed.preview.png)

- [独立评审 /root/review_systems](../../../history-witness--d5305138--p12/docs/reviews/systems-v3.md)：`pass`；[机器可读报告](../../../history-witness--d5305138--p12/docs/reviews/systems-v3.json)。

### 结果边界与保留的负结果

- 纯形式缩减可留下没有真实因果支撑的单个孤立 snapshot；显式依赖版保留三操作局部极小例。
- 依赖由用户声明，不证明真实因果关系；unknown 试验不能支持删除或最小性完成。

## P13 · 闭馆之后

原创八关终端潜行战役；局部视锥/照明/材质声音产生证据，报告者调查、同伴守外围，原证据年龄驱动改岗和失效，保存与回放绑定规则版本

版本：**1.1.0** · 类别：**B** · 领域终审：**通过**。

![闭馆之后 的实际输出](../../../shutterwatch--d5305138--p13/evidence/v3/cooperation-preview.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd shutterwatch--d5305138--p13
python3 -m shutterwatch
```

[说明与安装](../../../shutterwatch--d5305138--p13/README.md) · [项目当前事实](../../../shutterwatch--d5305138--p13/project.json) · [迭代记录](../../../shutterwatch--d5305138--p13/docs/iterations.md) · [负责人报告](../../../shutterwatch--d5305138--p13/docs/owner-report.md) · [实际演示 / 成果](../../../shutterwatch--d5305138--p13/evidence/v3/cooperation-preview.png)

- [独立评审 /root/review_creative](../../../shutterwatch--d5305138--p13/docs/reviews/creative-v3.md)：`pass`；[机器可读报告](../../../shutterwatch--d5305138--p13/docs/reviews/creative-v3.json)。

### 结果边界与保留的负结果

- 静态岗位可能被锁门或同伴挡住，线索过期后放弃；不会瞬移到岗位。
- 协作逃脱分支是返回入口并放弃任务，不能当第四关胜利；作者全状态辅助通关路线不是新玩家盲测。
- 原评审实际手动继续 walk 于 t27 被捕，随后真实 restart；没有把这段手动失败当成获胜。
- 评审自造 oracle 首轮错误读取 lamp id 而 KeyError；保留 oracles-01 失败，修正评审脚本后 oracles-02 全组通过，没有归因成生产缺陷。

## P14 · 纸偶动作谱

可复用标准化任务空间动作片段，按层重定时/替换/叠加/渐变/保持，明确接触所有权后约束刚性 IK；自包含计划在相容骨架之间复用并精确导出重放

版本：**1.1.0** · 类别：**D** · 领域终审：**通过**。

![纸偶动作谱 的实际输出](../../../pinjoint-score--d5305138--p14/outputs/v3/performance/contact-sheet.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd pinjoint-score--d5305138--p14
python3 -m pinjoint render examples/v3/performance.json --out my-performance
```

[说明与安装](../../../pinjoint-score--d5305138--p14/README.md) · [项目当前事实](../../../pinjoint-score--d5305138--p14/project.json) · [迭代记录](../../../pinjoint-score--d5305138--p14/docs/iterations.md) · [负责人报告](../../../pinjoint-score--d5305138--p14/docs/owner-report.md) · [实际演示 / 成果](../../../pinjoint-score--d5305138--p14/outputs/v3/performance/animation.mp4)

- [独立评审 /root/review_creative](../../../pinjoint-score--d5305138--p14/docs/reviews/creative-v3.md)：`pass`；[机器可读报告](../../../pinjoint-score--d5305138--p14/docs/reviews/creative-v3.json)。

### 结果边界与保留的负结果

- 接触冲突显式选择 later 仍可能出现约 1.9849 位移和 125 个未解目标；选择拥有者不保证连续性。
- 不可达片段保留约 1.3860 末端残差，激烈相邻关键帧会真实触发连续性诊断。

## P15 · 拆榫工坊

编辑连通体素拼件，保存完整 FIFO/visited/父链/当前候选和 pending 准入，跨进程累积工作恢复轴向群组 BFS；独立连续扫掠与逆装配后导出整件侵蚀制造网格

版本：**1.1.0** · 类别：**D** · 领域终审：**通过**。

![拆榫工坊 的实际输出](../../../interlock-forge--d5305138--p15/evidence/v3/run/custom/media/poster.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd interlock-forge--d5305138--p15
python3 scripts/reproduce_v3.py --out-dir reproduced-v3 --render --blender --video
```

[说明与安装](../../../interlock-forge--d5305138--p15/README.md) · [项目当前事实](../../../interlock-forge--d5305138--p15/project.json) · [迭代记录](../../../interlock-forge--d5305138--p15/docs/iterations.md) · [负责人报告](../../../interlock-forge--d5305138--p15/docs/owner-report.md) · [实际演示 / 成果](../../../interlock-forge--d5305138--p15/evidence/v3/run/custom/media/poster.png)

- [独立评审 /root/review_creative](../../../interlock-forge--d5305138--p15/docs/reviews/creative-v3.md)：`pass`；[机器可读报告](../../../interlock-forge--d5305138--p15/docs/reviews/creative-v3.json)。

### 结果边界与保留的负结果

- 固定图深度/半径/群组边界耗尽仍是 unknown；增加资源不会偷偷改变搜索问题。
- 检查点 checksum 不认证发布者或完整拒绝历史；SIGKILL、断电及 ready 前初始化不保证保存进度。

## P16 · 潮痕三联

事件谱驱动二维 MAC 不可压流场和三章影像；同一流场上以共享面 FCT、增益/损失限制及 SSP RK2 守恒输运染料，对照 bounded MacCormack，逐帧独立质量账本与完整配对检查点

版本：**3.0.0** · 类别：**A** · 领域终审：**通过**。

![潮痕三联 的实际输出](../../../vorticity-triptych--d5305138--p16/outputs/v3/conservative-print-preview.png)

先按项目 README 安装依赖，再在对应项目目录执行：

```sh
cd vorticity-triptych--d5305138--p16
python3 -m tidal compare-transport --study recipes/transport-study-v3.json --recipe recipes/tidal-seam.json --output outputs/my-comparison
```

[说明与安装](../../../vorticity-triptych--d5305138--p16/README.md) · [项目当前事实](../../../vorticity-triptych--d5305138--p16/project.json) · [迭代记录](../../../vorticity-triptych--d5305138--p16/docs/iterations.md) · [负责人报告](../../../vorticity-triptych--d5305138--p16/docs/owner-report.md) · [实际演示 / 成果](../../../vorticity-triptych--d5305138--p16/outputs/v3/tidemarks-conservative.mp4)

- [独立评审 /root/review_creative](../../../vorticity-triptych--d5305138--p16/docs/reviews/creative-v3.md)：`pass`；[机器可读报告](../../../vorticity-triptych--d5305138--p16/docs/reviews/creative-v3.json)。

### 结果边界与保留的负结果

- 最大质量残差/累计投入：作者 FCT 5.0242e-15；独立 long double 账本复核为 5.1172563e-15，控制组约 4.5143%。两种统计计算保留各自精度，分母为累计投入 0.1680064396，非末帧剩余质量。
- 本次 FCT 标量输运墙时为控制的 2.807 倍，并降低部分峰值和细纹，仍有局部条阶；不宣称画面或效率全面占优。
