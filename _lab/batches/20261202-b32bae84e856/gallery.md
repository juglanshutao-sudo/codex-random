# 批次作品与复现入口

从题目进入源码与运行说明。阶段以保存的评审记录为准。

| 项目 | 类别 | 操作或研究问题 | 体验与证据 | 阶段 |
|---|---|---|---|---|
| [P01 双面热脉冲](../../../contact-pulse--b32bae--p01/README.md) | 工程与科研 | 配对测温、有限体积传热与热阻剖面似然检验 | [体验](../../../contact-pulse--b32bae--p01/evidence/joint_residuals.png) | V3_pending_reverification |
| [P02 漏掉几圈？双间隔余角测速](../../../residue-tach--b32bae--p02/README.md) | 工程与科研 | 三次绝对余角观测的时刻最大公约数决定匀速别名周期，通过共同初相的圆周剖面似然穷举全部速度峰。 | [体验](../../../residue-tach--b32bae--p02/evidence/rates.png) | V3待复验 |
| [P03 复测批板](../../../retest-plates--b32bae--p03/README.md) | 工程与科研 | 逐组整数卷积比较板位成本，以逐批掩码重放实际排列，并按缺陷数精确计数全部等可能重排以对照超板概率。 | [体验](../../../retest-plates--b32bae--p03/evidence/spatial-risk.png) | V3待复验 |
| [P04 管中落球｜用实测壁阻因子核查黏度修正](../../../tube-fall--b32bae--p04/README.md) | 工程与科研 | 对比三种落球壁阻模型，在实测直径比与名义尺寸分组上复算，并传播球、管与行程的共享刻度及独立读数区间 | [体验](../../../tube-fall--b32bae--p04/evidence/wall_effect.png) | V3 待第三方复验 |
| [P05 符号依赖下限](../../../symbol-floor--b32bae--p05/README.md) | 实用软件 | 从 ELF 版本需求索引确定消费符号提供者，按架构投影 Debian symbols，回放两份清单与两份快照，逐包追溯抬高下限的符号与构建约束。 | [体验](../../../symbol-floor--b32bae--p05/evidence/v3/package.txt) | awaiting_independent_verification |
| [P06 会前合时 · Quorum Window](../../../quorum-window--b32bae--p06/README.md) | 实用软件 | 完整忙时快照覆盖、原始期间端点扫描与逐人阻挡证据 | [体验](../../../quorum-window--b32bae--p06/evidence/update-strict.json) | v3_ready_for_independent_review |
| [P07 晶胞体积复核台](../../../cell-volume-desk--b32bae--p07/README.md) | 实用软件 | 保留 CIF 数字的精度和原位地址，由度量行列式与显式协方差模型传播体积标准不确定度，分别核查体积比和独立项标准不确定度差 | [体验](../../../cell-volume-desk--b32bae--p07/examples/transcription.cif) | v1_ready |
| [P08 封底书号校样 · Edition Number Proof](../../../edition-number-proof--b32bae--p08/README.md) | 实用软件 | 按 ISBN 范围 XML 的两级闭区间确定分段，关联出版社版次登记、封底展示号与 EAN 主码，定位校验位正确的跨 SKU 错配。 | [体验](../../../edition-number-proof--b32bae--p08/index.html) | V1 |
| [P09 拆到哪一针](../../../bobbin-backtrack--b32bae--p09/README.md) | 创作工具 | 按可见编号、线色和上下关系区分固定双对相遇中的单原子漏步历史，选择最坏剩余数最小的可见检查 | [体验](../../../bobbin-backtrack--b32bae--p09/index.html) | v1 |
| [P10 支撑谱 · 单人舞谱的支撑与姿态](../../../support-score--b32bae--p10/README.md) | 创作工具 | 用有理数拍位及四个谱栏编译足部接触、承接、释放、持重与空中姿态，联动谱页、足印和拍位表 | [体验](../../../support-score--b32bae--p10/index.html) | V1 complete |
| [P11 合键裁决](../../../chord-verdict--b32bae--p11/README.md) | 基础系统 | QMK 普通键组合时序解释器，缓冲输入与候选组合，裁决嵌套规则并回放主机动作，搜索单事件的毫秒临界点 | [体验](../../../chord-verdict--b32bae--p11/index.html) | v1_ready_for_review |
| [P12 第三颗星 · 等高度圈球面实验台](../../../third-star--b32bae--p12/README.md) | 工程与科研 | 两个测高平面与单位球求交，再按第三星的角残差检验对称候选 | [体验](../../../third-star--b32bae--p12/index.html) | V1 待独立审查 |
| [P13 借还街区](../../../debt-district--b32bae--p13/README.md) | 游戏 | 在连通无向街区图上安放拨款并承诺额度，对手可重复选点提款，玩家通过可逆的整数拉普拉斯借贷清债。 | [体验](../../../debt-district--b32bae--p13/index.html) | v1_complete |
| [P14 留一个空孔](../../../empty-aperture--b32bae--p14/README.md) | 视觉与交互 | 共用连续积分的转速相位扫过七圈圆周孔掩模，独立气门把几何重复、孔宽和错位写成三段复调声盘小品。 | [体验](../../../empty-aperture--b32bae--p14/demo/triptych.wav) | v1_complete |
| [P15 蜂巢纸吊灯](../../../cellular-lantern--b32bae--p15/README.md) | 创作工具 | 分段半剖面、带宽内取最小半径的交替胶行、偶数层闭环、三维纸叶与原大纸样 | [体验](../../../cellular-lantern--b32bae--p15/index.html) | v1_ready |
| [P16 绳结账房](../../../cord-accounts--b32bae--p16/README.md) | 基础系统 | 经典数值型 khipu 的逐位观测转录、十进制进位约束求解、多解见证及反向结图 | [体验](../../../cord-accounts--b32bae--p16/index.html) | V1 |
