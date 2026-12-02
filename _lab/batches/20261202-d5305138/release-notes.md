# 批次 20261202-d5305138 · V3 发布记录

<!-- lab-final-delivery -->
## 最终交付记录

**16/16 项的完整成果载荷已进入 main 并真实回读；24/24 份最终领域评审通过，六个 Important 均已由原评审员复验关闭。原交付审计员已对该主分支载荷签署最终 pass。**

记录时间：2026-12-03T00:39:08.542157+08:00（Asia/Shanghai）。

| 证明 | 固定值 |
| --- | --- |
| main 上的成果载荷 commit | `9c3bd8e4f2113a1e67afa4ac925ce2868b3666e9` |
| 成果载荷根 tree | `6accda65772f1f3ac5289a6739cbeb7b79969fa8` |
| 实际回读时 main commit | `9c3bd8e4f2113a1e67afa4ac925ce2868b3666e9` |
| [原始回读凭据](delivery/main-payload-readback.json) SHA-256 | `4778fec1042b697bec1da42d3725bc9778ae9c38d18324c208fc4d36cff55844` |
| [原交付审计](release-audit/FINAL-9C3BD8.json) SHA-256 | `7854ee61d39bf0d34bbe13669efd60d8e0564f6babacbd4bc28b2c6b816eb3f5` |

以上 commit 证明已发布的源码、成品、原始数据与最终领域报告。本段及随后生成的状态/目录是后续交付记账；其未来保存 commit 未在此预填。其他团队在 main 上的后续正常推进，不改变该固定载荷及已核实的本批内容。共同登记与全局目录的后续保存仍由主智能体实际执行并回读。

## 完成登记已实际回读

共同登记在 `2e9d7cc6f82a83abcbee0a06ef2f8af0e123940d` 完成正常条件更新，随后实际获取并逐字节核对本批16份记录。原负责人、机制、claim事件及1124—1139原序号保持不变；其他批次与历史事件没有变化。[完成登记回执](delivery/coordination-complete-readback.json)。

## 交付记账已进入主分支并回读

交付元数据、16/16完成状态、最终审计原件、统一展示和全局目录已在 `1db992eca54cb8198d0ace552e8ff58a602dff61` 保存，并实际获取远端main验证。项目生产文件与24份领域终审报告相对成果载荷均未改动。[实际记账回读](delivery/bookkeeping-readback.json)；[原人记账审计](release-audit/BOOKKEEPING-4342.md)。 [实际主分支交付闭环终核](release-audit/CLOSURE-1DB992.md)。本批所有交付门已闭合；后续证据归档提交只保存本次真实回读，不要求报告自含其所在commit。

## 交付前记录（保留历史）

下面保留交付前快照及当时的 0/16 或待回读表述；当前交付事实以本页上方的固定证明为准。

**16 项生产实现已冻结；16/16 项达到各自最终独立评审人数要求；已有 24/24 份最终领域评审。完整交付计数仍为 0：主分支整合、完整远端文件回读与统一索引/展示核验由主智能体完成后才计入。**

本记录以 2026-12-02 的真实作者材料和独立最终报告汇总。当前待终审：无。不把分配任务、作者自测或仅分支保存当作完整交付。项目当前事实入口为各自 `project.json` 的 `current_review` 和其引用的原始报告；被冻结 README/owner/iterations 中的待审文句保留当时提交语境。

### 项目与可检查的成果

| 槽位 / 版本 | 已实现的机制 | 实际验证与成品 | 保留的负结果或边界 |
| --- | --- | --- | --- |
| P01 [Bridge Ratio · 桥路比值量测](../../../bridge-ratio--d5305138--p01/README.md)<br>3.0.0 · F | 由公共潜变量构造相关有界分压反演；完整协方差 GUM、自适应分位区间与独立概率参考；增加相关增益/偏置校准和精确公共增益抵消 | 9 项作者测试；24 格原实验保留；七个校准案例及 21 文件逐字节重开；C 评审独立 8,126,464 个实现输入，A/B/C 各自通过。 [成果](../../../bridge-ratio--d5305138--p01/evidence/study/map.png) · [运行说明](../../../bridge-ratio--d5305138--p01/README.md) · [评审1](../../../bridge-ratio--d5305138--p01/docs/reviews/research-a-v3.md) / [评审2](../../../bridge-ratio--d5305138--p01/docs/reviews/research-b-v3.md) / [评审3](../../../bridge-ratio--d5305138--p01/docs/reviews/research-c-v3.md) | 六格达到抽样上限，H1 见证中编号为 3、8 的格点也未满足端点精度；区间概率质量与端点收敛分开陈述。 精确公共增益相消不表示实际仪器已校准；重建后的校准协议明确已知此前结果，不称盲预注册。 |
| P02 [Sqrt Observer · 平方根观测器](../../../sqrt-observer--d5305138--p02/README.md)<br>3.0 · F | QR 平方根、Joseph 与减法协方差滤波使用相同观测；以实际存储模型的高精度后验分离输入表示误差和递推误差，保留无效先验边界 | 8 项作者测试；V1 288 次运行、9,090 步；V3 36 条件、560 步、1,680 指标行；C 评审 636 个 110 位独立比较，A/B/C 各自通过。 [成果](../../../sqrt-observer--d5305138--p02/evidence/study/errors.png) · [运行说明](../../../sqrt-observer--d5305138--p02/README.md) · [评审1](../../../sqrt-observer--d5305138--p02/docs/reviews/research-a-v3.md) / [评审2](../../../sqrt-observer--d5305138--p02/docs/reviews/research-b-v3.md) / [评审3](../../../sqrt-observer--d5305138--p02/docs/reviews/research-c-v3.md) | V1 H2 在冻结网格被反驳；归一化后重复的条件不算独立样本。 共同可精确表示模型中 Joseph 协方差中位误差 6.894e-8 小于 QR 的 7.803e-8。 float32 致稠密初始协方差不定时仍保留总误差，但 96 行不提供不存在的高斯模型归因。 |
| P03 [Constraint Rig · 闭链约束台](../../../constraint-rig--d5305138--p03/README.md)<br>3.0 · F | 带物理有符号时钟的三子步 RATTLE 组合、普通 RATTLE 与双投影 RK4；独立约化动力学分离几何残差、轨迹误差和实际失败工作 | 9 项测试；72 对前进/反向轨迹、9 次保留的近肘节失败；A/B/C 包含独立高精度非线性椭圆函数和轨迹反例检查。 [成果](../../../constraint-rig--d5305138--p03/evidence/composition/convergence.png) · [运行说明](../../../constraint-rig--d5305138--p03/README.md) · [评审1](../../../constraint-rig--d5305138--p03/docs/reviews/research-a-v3.md) / [评审2](../../../constraint-rig--d5305138--p03/docs/reviews/research-b-v3.md) / [评审3](../../../constraint-rig--d5305138--p03/docs/reviews/research-c-v3.md) | 12 个紧容差等力调用比较中，三子步均优于普通 RATTLE，但投影 RK4 的末端误差 12/12 更小。 松约束负支观察阶约 0.2255，九个近肘节尝试全部失败；不能把形式四阶当成通用精度保证。 |
| P04 [Singularity Route · 奇异位形走线](../../../singularity-route--d5305138--p04/README.md)<br>3.0 · F | 平面 3R 机械臂的公平校准阻尼对照；在非零误差且局部响应停滞时，以同一有限预算搜索零空间方向并按真实正运动学下降接受 | 6 项测试；72 校准/48 留出运行和 30 条 V3 配对轨迹；已知径向目标终点误差 50 mm 降到 0.418–0.429 mm；A/B/C 各自通过。 [成果](../../../singularity-route--d5305138--p04/evidence/escape/radial.png) · [运行说明](../../../singularity-route--d5305138--p04/README.md) · [评审1](../../../singularity-route--d5305138--p04/docs/reviews/research-a-v3.md) / [评审2](../../../singularity-route--d5305138--p04/docs/reviews/research-b-v3.md) / [评审3](../../../singularity-route--d5305138--p04/docs/reviews/research-c-v3.md) | V1 H1 被反驳，远场 H2 相等发生在自适应阻尼未激活的条件。 成功轨迹仍有 56–58 mm 过冲和 32 rad/s² 加速度；独立可达微小内缩目标仍可耗尽 12 次预算而零接受。 |
| P05 [周转器材台 · Asset Turn](../../../asset-turn--d5305138--p05/README.md)<br>3.0.0 · C | 按固定套件成员合并含清洁时长的禁止开始区间，解释共同空档；版本化计划与采纳事务重新核对真实借还、维修、逾期和候补状态 | 10 项测试；独立 660 个分钟集合查询、50 条真实 CLI、两场真实双进程竞争各仅一方成功，备份/重开/篡改拒绝通过。 [成果](../../../asset-turn--d5305138--p05/examples/planning.py) · [运行说明](../../../asset-turn--d5305138--p05/README.md) · [评审1](../../../asset-turn--d5305138--p05/docs/reviews/ops-v3.md) | 维修或逾期归还没有确定释放时刻时返回 unknown；命名计划是快照，不能占住未来时段。 |
| P06 [班表修复器](../../../roster-repair--d5305138--p06/README.md)<br>V3 · C | 严格先最少改动、再最小平方负荷的班表修复；前缀资格与每日容量检查、可保留承诺上界和受容量限制的凸工作量松弛用于安全剪枝 | 9 项测试；独立 149 输入/80,991 完整分配/16,076 合法前缀与 745 低预算运行；十天二十席位从 12,000 节点 unknown 到 51 节点证明 [1,100]。 [成果](../../../roster-repair--d5305138--p06/evidence/v3/ten-day/brief.txt) · [运行说明](../../../roster-repair--d5305138--p06/README.md) · [评审1](../../../roster-repair--d5305138--p06/docs/reviews/ops-v3.md) | 独立复跑中简单缺勤例墙时由 0.178 ms 增至 0.622 ms；减少节点不保证所有输入更快。 62 个不可完成前缀未被松弛识别；预算不足带可行 incumbent 仍是 unknown。 |
| P07 [孔板排布册 / Plate Ledger](../../../plate-layout--d5305138--p07/README.md)<br>1.1.1 · C | 真实孔位图的双色分量方向构造与通用有界计数 CSP，结合可回退支持 bitset、残余行列容量传播和软平衡交换；冻结初始见证并独立逐孔核验 | 52 项测试；独立 99 输入、157,825 完整分配、198 auto/CSP 结果；63 安装后 CLI，六组重开 90 文件相同；38 页新 PDF 实际查看。 [成果](../../../plate-layout--d5305138--p07/evidence/v3-refinement/preview-print-original-96.png) · [运行说明](../../../plate-layout--d5305138--p07/README.md) · [评审1](../../../plate-layout--d5305138--p07/docs/reviews/ops-v3.md) | 满 384 孔四色紧行列上限存在独立合法见证，但三种子均耗尽约 5,000,000 工作单位，保留 unknown。 原 384 孔软目标由 0.17745989 变为 0.181124；硬可行初始化改进不等于每次软优化更优。 |
| P08 [夹持力域工作台 / Wrench Fixture](../../../wrench-fixture--d5305138--p08/README.md)<br>1.1.1 · C | 二维有限摩擦接触力矩截面；精确有理标量对偶与可行分配相等证据构成支持最优证书，自适应内外多边形和独立标准库重放；极端数值使用紧向上平方根和单位缩放 | 55 项测试；独立 69 精确算例/1,371 活跃基/332 支持点；原 Important 极小容量触发、283 紧致平方根性质与实际渲染由原 reviewer 复验关闭。 [成果](../../../wrench-fixture--d5305138--p08/v3/demo/edited/adaptive.png) · [运行说明](../../../wrench-fixture--d5305138--p08/README.md) · [评审1](../../../wrench-fixture--d5305138--p08/docs/reviews/ops-v3.md) | HiGHS status 0 的真实病态尺度候选支持与精确值相差约 480 N；成功标志和小残差不单独证明最优。 内集已完整时外界仍可能过松而保留 budget_exhausted；有理计算和重放显著增加成本。 |
| P09 [Window Courier · 有序信使](../../../window-courier--d5305138--p09/README.md)<br>1.1.0 · G | 有限 epoch/seq Selective Repeat 真实字节传输；用完整 wire 字节及出现次数绑定干预，实际重执行缩减固定输入/配置/精确错误的见证，并复核单删除邻域 1-minimal | 35 项测试、288 条件原矩阵；独立 reviewer 237 条实际顶层命令和 148 子集 wire 模型对照；DATA 6→1、ACK 6→2，保存重开和安装后流程通过。 [成果](../../../window-courier--d5305138--p09/evidence/v3/workflow/reduction-preview.png) · [运行说明](../../../window-courier--d5305138--p09/README.md) · [评审1](../../../window-courier--d5305138--p09/docs/reviews/systems-v3.md) | 不安全 seq-only 可完成协议却错交字节或只交付 8/12 字节；该失败模式被明确保留用于比较。 存在真实 unknown 邻居时拒绝最小性主张；1-minimal 仅针对固定整项干预删除邻域。 |
| P10 [借用路径镜 · Borrow Lens](../../../borrow-lens--d5305138--p10/README.md)<br>1.1.0 · G | 自定义所有权 IR 上的 CFG 活跃性与 may 固定点，独立具体解释器交叉核验；新增最短 syntactic future-use 路径，严格区分静态解释与可执行错误见证 | 48 项测试；作者 96 CFG/8,504 简单路径前缀/1,920 查询，独立 reviewer 1,536 个 Bellman 距离查询；新旧 witness 与安装后入口通过。 [成果](../../../borrow-lens--d5305138--p10/evidence/v3/loop-conflict.png) · [运行说明](../../../borrow-lens--d5305138--p10/README.md) · [评审1](../../../borrow-lens--d5305138--p10/docs/reviews/systems-v3.md) | may-only 示例可以有 why-live 路径但没有具体错误 witness；静态合流失去分支相关性。 状态闭包安全不等于程序终止，预算不足不证明安全。 |
| P11 [内容边界快照 · Boundary Vault](../../../boundary-vault--d5305138--p11/README.md)<br>1.1.0 · G | C++ FastCDC 与不可变内容寻址，逐块及整文件验证后原子发布恢复目录；全图可达性审计和排他锁下显式残留清理，旧计划或损坏项阻止删除 | 31 项作者测试、148 条恢复 CLI、31 次恢复字节对照；独立 reviewer 原 4097 字节路径触发与相邻边界复验关闭 Important，真实 unlink 中断再续和旧计划拒绝通过。 [成果](../../../boundary-vault--d5305138--p11/evidence/demo/boundaries.png) · [运行说明](../../../boundary-vault--d5305138--p11/README.md) · [评审1](../../../boundary-vault--d5305138--p11/docs/reviews/systems-v3.md) | 未知或损坏残留会阻止清理；recover 不重建丢失快照或修复损坏。 进程退出探针不等于物理断电，合作 flock 不防恶意同用户在最后检查与 unlink 间替换。 |
| P12 [History Witness · 并发历史证词](../../../history-witness--d5305138--p12/README.md)<br>1.1.0 · G | 事件时刻 JSON 值快照、实时偏序下的线性化状态搜索和独立证人重放；在显式历史绑定依赖下删除传递闭包，重新执行验证所声明的局部最小性 | 47 项作者测试；64 声明依赖图/224 闭子集/336 删除闭包；独立 reviewer 13 图/121 闭集合/308 Warshall 比较，原可变载荷记录缺陷由原人复验关闭。 [成果](../../../history-witness--d5305138--p12/artifacts/pending-observed.preview.png) · [运行说明](../../../history-witness--d5305138--p12/README.md) · [评审1](../../../history-witness--d5305138--p12/docs/reviews/systems-v3.md) | 纯形式缩减可留下没有真实因果支撑的单个孤立 snapshot；显式依赖版保留三操作局部极小例。 依赖由用户声明，不证明真实因果关系；unknown 试验不能支持删除或最小性完成。 |
| P13 [闭馆之后 · Shutterwatch](../../../shutterwatch--d5305138--p13/README.md)<br>1.1.0 · B | 原创八关终端潜行战役；局部视锥/照明/材质声音产生证据，报告者调查、同伴守外围，原证据年龄驱动改岗和失效，保存与回放绑定规则版本 | 52 项作者测试经独立重跑；96 个自造声图、1440 反事实拍；4 个真实 80×40 PTY 含 t163→165 协作与45→46→45重放；规则2战役721动作/8关/1772拍，旧规则1的723动作另验；原 Minor 已原人关闭。 [成果](../../../shutterwatch--d5305138--p13/evidence/v3/cooperation-preview.png) · [运行说明](../../../shutterwatch--d5305138--p13/README.md) · [评审1](../../../shutterwatch--d5305138--p13/docs/reviews/creative-v3.md) | 静态岗位可能被锁门或同伴挡住，线索过期后放弃；不会瞬移到岗位。 协作逃脱分支是返回入口并放弃任务，不能当第四关胜利；作者全状态辅助通关路线不是新玩家盲测。 原评审实际手动继续 walk 于 t27 被捕，随后真实 restart；没有把这段手动失败当成获胜。 评审自造 oracle 首轮错误读取 lamp id 而 KeyError；保留 oracles-01 失败，修正评审脚本后 oracles-02 全组通过，没有归因成生产缺陷。 |
| P14 [纸偶动作谱 · Pinjoint Score](../../../pinjoint-score--d5305138--p14/README.md)<br>1.1.0 · D | 可复用标准化任务空间动作片段，按层重定时/替换/叠加/渐变/保持，明确接触所有权后约束刚性 IK；自包含计划在相容骨架之间复用并精确导出重放 | 23 项作者测试；新 9 秒/216 帧作品；独立评审完整编辑/组合/53 帧范围重放与解析仿射 oracle，216 帧几何核验；两个 Important 均原人关闭，四片完整解码。 [成果](../../../pinjoint-score--d5305138--p14/outputs/v3/performance/contact-sheet.png) · [运行说明](../../../pinjoint-score--d5305138--p14/README.md) · [评审1](../../../pinjoint-score--d5305138--p14/docs/reviews/creative-v3.md) | 接触冲突显式选择 later 仍可能出现约 1.9849 位移和 125 个未解目标；选择拥有者不保证连续性。 不可达片段保留约 1.3860 末端残差，激烈相邻关键帧会真实触发连续性诊断。 |
| P15 [拆榫工坊 / Interlock Forge](../../../interlock-forge--d5305138--p15/README.md)<br>1.1.0 · D | 编辑连通体素拼件，保存完整 FIFO/visited/父链/当前候选和 pending 准入，跨进程累积工作恢复轴向群组 BFS；独立连续扫掠与逆装配后导出整件侵蚀制造网格 | 49 项测试；三套分段/连续图状态一致，累计工作 47/4083/108190；独立新图和真实 SIGINT/SIGTERM 恢复；19 件 STL 独立审计、OpenSCAD 往返及四片完整解码。 [成果](../../../interlock-forge--d5305138--p15/evidence/v3/run/custom/media/poster.png) · [运行说明](../../../interlock-forge--d5305138--p15/README.md) · [评审1](../../../interlock-forge--d5305138--p15/docs/reviews/creative-v3.md) | 固定图深度/半径/群组边界耗尽仍是 unknown；增加资源不会偷偷改变搜索问题。 检查点 checksum 不认证发布者或完整拒绝历史；SIGKILL、断电及 ready 前初始化不保证保存进度。 |
| P16 [潮痕三联 · TIDEMARKS](../../../vorticity-triptych--d5305138--p16/README.md)<br>3.0.0 · A | 事件谱驱动二维 MAC 不可压流场和三章影像；同一流场上以共享面 FCT、增益/损失限制及 SSP RK2 守恒输运染料，对照 bounded MacCormack，逐帧独立质量账本与完整配对检查点 | 17 项测试；原片和两部新片均 72 秒/1728 帧，六幅印作；独立从 18 分片恢复六状态，逐行核验 3456 账本；主网格真实 24 步续算等价与新小网格全 1728 帧通过，原 Important 已原人复验关闭。 [成果](../../../vorticity-triptych--d5305138--p16/outputs/v3/conservative-print-preview.png) · [运行说明](../../../vorticity-triptych--d5305138--p16/README.md) · [评审1](../../../vorticity-triptych--d5305138--p16/docs/reviews/creative-v3.md) | 最大质量残差/累计投入：作者 FCT 5.0242e-15；独立 long double 账本复核为 5.1172563e-15，控制组约 4.5143%。两种统计计算保留各自精度，分母为累计投入 0.1680064396，非末帧剩余质量。 本次 FCT 标量输运墙时为控制的 2.807 倍，并降低部分峰值和细纹，仍有局部条阶；不宣称画面或效率全面占优。 |

### 可复制的运行入口

以下命令均从对应项目目录运行，依赖和可选渲染工具见各 README。生成目录使用尚不存在的新名称；已有输出的拒绝/重用规则以项目说明为准。P16 从新克隆快速核验随项目保存的成品：先运行 `python3 tools/checkpoint_parts.py restore`，再运行 `python3 -m tidal verify-comparison --output outputs/v3`；恢复逐片与整文件核对 SHA，不需要未提交的原始 NPZ 缓存。表中生成命令使用新的 `outputs/my-comparison`，不会把历史作品目录当作新任务输出。

| 槽位 | 目录 | 入口 |
| --- | --- | --- |
| P01 | `bridge-ratio--d5305138--p01` | `python3 -m bridge_ratio calibration examples/affine-calibration.json --out calibration-run` |
| P02 | `sqrt-observer--d5305138--p02` | `python3 -m sqrt_observer attribution --out attribution-run` |
| P03 | `constraint-rig--d5305138--p03` | `python3 -m constraint_rig simulate examples/rig.json --method triple --out composed-run` |
| P04 | `singularity-route--d5305138--p04` | `python3 -m singularity_route escape-study --out escape-run` |
| P05 | `asset-turn--d5305138--p05` | `python3 examples/planning.py` |
| P06 | `roster-repair--d5305138--p06` | `python3 cli.py solve examples/ten-day-repair.json repair10 --nodes 12000` |
| P07 | `plate-layout--d5305138--p07` | `python3 -m plate_layout plan examples/kinase-96.json --seed 20261202 --out output/my-plate` |
| P08 | `wrench-fixture--d5305138--p08` | `python3 -m wrench_fixture refine examples/bench_fixture.json --case drilling --out output/my-force-slice --budget 32 --tolerance 0.05` |
| P09 | `window-courier--d5305138--p09` | `python3 -m window_courier simulate examples/payload.bin --output out/demo --faults examples/mixed-faults.json --seq-bits 2 --window 2 --chunk-size 16 --seed 7` |
| P10 | `borrow-lens--d5305138--p10` | `python3 -m borrow_lens analyze examples/last_use.own --details` |
| P11 | `boundary-vault--d5305138--p11` | `make demo` |
| P12 | `history-witness--d5305138--p12` | `python3 -m history_witness check examples/pending-observed.jsonl --model cas-register --output run/result.json --witness run/witness.json --svg run/history.svg` |
| P13 | `shutterwatch--d5305138--p13` | `python3 -m shutterwatch` |
| P14 | `pinjoint-score--d5305138--p14` | `python3 -m pinjoint render examples/v3/performance.json --out my-performance` |
| P15 | `interlock-forge--d5305138--p15` | `python3 scripts/reproduce_v3.py --out-dir reproduced-v3 --render --blender --video` |
| P16 | `vorticity-triptych--d5305138--p16` | `python3 -m tidal compare-transport --study recipes/transport-study-v3.json --recipe recipes/tidal-seam.json --output outputs/my-comparison` |

P13 是真实交互游戏；`python3 -m shutterwatch --keys` 使用 POSIX 即时按键。其普通命令作者通关路线经过全状态辅助设计，证明可达性与保存/重放一致，不能代替新玩家盲测。P11 的 `make demo` 构建 C++20 分块器并执行演示；P14/P15 的影片生成另需 FFmpeg，P15 完整渲染另需 Blender/OpenSCAD。没有将这些项目强制包装成网页。

### 独立审查与问题关闭

每个项目有自己的原始负责人 `/root/p01` 至 `/root/p16`。四项探索项目分别由 `/root/research_a`、`/root/research_b`、`/root/research_c` 承担三项独立责任；普通项目由适任的 `/root/review_ops`、`/root/review_systems`、`/root/review_creative` 实际执行最终审查。累计任务按主智能体加最多三名子智能体的真实并发上限分波；没有把同一人三份角色表伪装成三名研究评审。完整派发与绑定记录在 [批次状态](state.json) 与原始 reviewer 文件。

| Important ID | 原缺陷 | 实际关闭状态 |
| --- | --- | --- |
| P08-OPS-V3-001 | 合法极小容量的精确平方先转 float 下溢，引出逐 ULP 非终止循环；相关绘图把正界画成零。 | 由原评审 /root/review_ops 实际复验 closed；[报告与原始证据](../../../wrench-fixture--d5305138--p08/docs/reviews/ops-v3.json) |
| P11-SYS-001 | verify 接受完整 UTF-8 路径 4097 字节，但 restore 无法恢复。 | 由原评审 /root/review_systems 实际复验 closed；[报告与原始证据](../../../boundary-vault--d5305138--p11/docs/reviews/systems-v3.json) |
| P12-SYS-001 | 可变参数、初始值和响应引用能改写已完成记录并改变历史判定。 | 由原评审 /root/review_systems 实际复验 closed；[报告与原始证据](../../../history-witness--d5305138--p12/docs/reviews/systems-v3.json) |
| P14-CR-001 | NaN 数值通过姿态审计形成错误保证。 | 由原评审 /root/review_creative 实际复验 closed；[报告与原始证据](../../../pinjoint-score--d5305138--p14/docs/reviews/creative-v3.json) |
| P14-CR-002 | force 导出识别不严，能删除无关目录的 precious 文件。 | 由原评审 /root/review_creative 实际复验 closed；[报告与原始证据](../../../pinjoint-score--d5305138--p14/docs/reviews/creative-v3.json) |
| P16-CR-001 | 只改 checkpoint gap 而不改旧数组/hash，加载与零步续算仍接受不一致几何。 | 由原评审 /root/review_creative 实际复验 closed；[报告与原始证据](../../../vorticity-triptych--d5305138--p16/docs/reviews/creative-v3.json) |

初审的 `changes_required`、原始输入、失败退出和原 reviewer 复验均保留。P07 两项 Minor（清单范围循环与类别字段）已由原 reviewer 复验关闭。P13 灯灭提示 Minor P13-CR-OBS-001 已由原 reviewer 对 use/cover 两条路径、重开与重复 cover 邻域及真实 PTY 复验关闭；其原始最终报告保留完整证据。作者实际执行与评审实际执行分开计数，测试内部子进程没有凭空扩成顶层命令。

### 研究结论与配额

P01–P04 为四项真实探索，均提出并检验了可反驳问题，四项当前均完成 A/B/C 最终独立评审。P01 的区间质量结论有六个端点精度受限格；P02 保留 H2 反驳及 Joseph 胜出的控制；P03 保留松容差失阶、RK4 末端优势及所有近肘节失败；P04 保留主 H1 拒绝与“可达但有限试探不动作”的反例。研究成果是在声明范围内的支持、部分支持或反驳，不是普遍领先主张。

需求配额至少由四个 category C 项目 P05–P08 的具体公开工作流材料、可观察改善与完整工具流程支撑；选题登记另外标记 P01/P03/P04/P11/P14/P15 的需求依据，合计 10 项登记需求候选。最终配额只在这些项目完成所有交付门后计入。每项原资料记录保留至少三个相关参照及实际阅读边界，没有虚构访谈、采用率或成熟生态的整体替代能力。

### 保存、复现与许可边界

同一批次经历两次文件系统丢失及多次编排重置，沿用同一批次、槽位和作者身份恢复。可精确重建的文件有逐字节证据；P15 三张 Blender hero 是明确标记的新渲染。已丢失的历史 raw review 没有被伪造为找回，受影响项目以新的独立执行补齐最终验证。P16 的分片保留完整原 NPZ 字节，原片和新片完整时长、原始数值与失败记录均保留。传输适配、索引、元数据和展示整合不计作第 17 个项目或科学创新。 P16 原评审员以六个原始状态记录核实主流场为 320×180、染料为 960×540，并保留报告尺寸笔误的[透明勘误](../../../vorticity-triptych--d5305138--p16/docs/reviews/creative-v3-evidence/scalar-grid-erratum.json)；原始数组、实验结果与通过结论未改变。

规范源绑定只排除 `project.json`、`docs/owner-report.md`、`docs/iterations.md` 和 `docs/reviews/**`；README、技术文档、作品与数值证据仍在 production canonical 内。各作者较小的 source-only 清单不替代该完整绑定。不同 review commit 可以具有相同 canonical，最终远端等价必须通过真实树/文件回读建立；本记录不替代该步骤。

项目已有 LICENSE 时按该文件处理。P01–P06、P16 当前未提供单独 LICENSE/COPYING/NOTICE；本发布记录不替用户新增开放源码许可，也不因可阅读源码推定额外复用授权。第三方库、字体和引用作品仍保留各自条款，具体来源在各项目参考记录。

### 当前剩余交付门

领域审查已完成：16/16 项通过、24/24 份最终领域报告，六个 Important 均由各原 reviewer 实际复验关闭。剩余交付门如下：

1. 所有本批源码、实际成品和独立原始证据完整上传，并建立已审 canonical 到远端保存版本的映射。
2. 从最新主分支整合，仅修改本批拥有文件及必要公共索引；保留其他团队作品、元数据和手工说明，按当前全部项目重新生成目录。
3. 独立批次交付审计确认完整路径、依赖、配额、审查关系、绑定、远端读回与统一展示，然后由主智能体更新完成数量和共同登记。

本文件是当前候选发布说明；最终主分支提交和远端验证完成记录由批次主智能体追加，不在证据未发生时预填。
