# 独立终审 · 实验问题、数据出处与适用范围

评审人 `/root/review_literature`，2026-12-02 UTC，未参与受审项目开发。通过 `git archive` 将候选提取至 `/tmp/c1-rev-lit/v3`。P01–05 与 P16 使用共同快照 `870383fa821f86b17f5f88fa9173595caf10ca04`，P13 使用另行指定的 `117dcc63b63f210b523469dbeea8f6460de1dd67`。项目原始提交和受审目录树如下；结论限定于本表职责。

| 20261201-c1d9afb7 槽位 | 项目候选提交 | 受审目录树 | 结论 |
|---|---|---|---|
| P01 fringe-wash | b7109118ff9be16a45ba58052e613795dc1f532a | eec2eff9a66bc56a00d43cea0e5819cf1bb19cad | 通过，欠采样边界明确 |
| P02 queue-orbit | 83ec8021ab0307cec085f647b8f67e973b955d15 | f901a58cfdea0806ac7b8bdf5604c61f66a56d70 | 通过，等工作量与等等待的区别已验证 |
| P03 steady-slew | 3469422846a135309d0978886e00f828c7e91e5e | 41e36842a10c66d7ecf70887b32706e5d9479740 | 通过，结论限于跟踪时间和驻留设定 |
| P04 edit-corridor | 344819fdcb139e161572a0eb5d34e9e276d1438d | 01256b447a6176efff9f42afaafd7828695b5a30 | 通过，提前停止及其检查成本可核对 |
| P05 folio-sort | d220222e27c1b0cdb64a3f14d6bf0d7779c3a179 | 88d4016daf0c4c028d1ca070f676281d2cee142c | 通过，V1 三项更正均复验关闭 |
| P13 margin-tagger | 117dcc63b63f210b523469dbeea8f6460de1dd67 | 956d4a84d663160d885b3a9f1e743fcfb63641a3 | 通过，语料和 K=100 的测量范围已核实 |
| P16 frame-lattice | 870383fa821f86b17f5f88fa9173595caf10ca04 | 59ac6d78ae5a75794d745b948b76a6cea27e57e3 | 力学问题、方法及教学范围通过；早期两轮登记时序的证据限制见下文 |

## P01–P04 的新增边界

- **P01。** `python3 -B fringe.py case examples/thick-film.json --samples 512` 在 4,096 个往返周期上给出的采样 R=0.040000，连续谱带参考 R=0.206611570248，状态为 disagrees。谱带均匀覆盖整数个周期，使各阶非恒定谐波的积分消失；连续值可独立从非相干强度和得到。输入在 512 个中点上发生混叠，逐点能量误差仍只有 2.22×10⁻¹⁶。文档区分了傅里叶级数截断误差、采样误差与材料模型误差，未将示例推广至一般探测响应。
- **P02。** `python3 -B sensitivity.py sweep --out ../queue-sensitive` 随后 `diff -rq evidence/sensitivity ../queue-sensitive` 无差异。128 条到达轨迹、1,792 次调度、配对无缺失。独立读出三单 short-low 见证，FIFO 三项等待为 0、0.90、1.05，strict 为 0、0.80、10.90。逐单需求在策略间相同，更换运行顺序仍能改变总等待；可变服务时间已超出原 H3 的前提。敏感度程序对 age=0 逐单与 FIFO 比较。新试验保留固定混合服务时间总量，明确同轨作业时长彼此依赖。
- **P03。** `python3 -B tracking.py case h5-g92-t120-d0-n7 --tracking-time-s 5` 返回普通/反算 IAE 分别为 959.0075/3179.0435 °C·s，切换积分 −110.835278%。`case h420-g92-t175-d16-clean --tracking-time-s 100000` 的反算释放时间为 382 s，改善 0.4126%，未达到原来的 20% 门槛。积分更新在持续上限饱和时误差系数为 Ki−Kp/Tt，Tt=Kp/Ki 可消除此项，这项代数性质无法给出全闭环最优调参。文档采用的解释与此相符。
- **P04。** `python3 -B corridor.py XXabcdefgh abcdefgh -k 2 --method frontier --compare` 返回距离 2；带内计算 37 格、扫描 29 个槽、单点检查 9 次，完整基线为 80 格。删去前缀 XX 构成可达的两步路径；长度差给出下界 2。单点见证失败时若直接拒绝，将破坏这一工况。实现通过回查整行防止误拒，同时列出额外成本，未将操作次数宣传为实测用时。P01–P04 在本评审中没有待办项。[V1 题目与文献审核](literature-v1.md)

## P05 的 V1 问题与实际入库流程

使用 V1 原始独立 XML 重跑 `python3 -B folio.py --json FILE`，其中 OCLC 和缺项样本取自同一已固定的 MARC4J 上游提交。

| V1 发现 | V3 观察 | 判定 |
|---|---|---|
| 001 内嵌子元素会截断身份；无代码的 020 丢失原文 | 含 A、子元素和尾文字 B 的 001 返回 2，定位记录 1:1 的 001[1]，整批无报告。无代码的上游 020 现在返回 missing_subfield_code，含 020[1]/subfield[1] 和原文 0679450041 (acid-free paper) | 关闭 |
| 只含 $q 的 020 静默消失 | 返回 orphan_qualifier，位置 020[1]$q[1]，原文 paperback。常规 020 含两个 $q 时仍保留 pbk. 和 v. 1 的顺序 | 关闭 |
| Shift_JIS 声明误走“有发现”退出码并抛出 traceback | 标准输出及指定新文件两种运行均返回 2，错误包含输入路径。指定的文件未创建 | 关闭 |

独立上游 OCLC 814388508 的两个 020$a 分别为 9789608838765 和 9608838762，均归一为同一 ISBN-13，单记录零组零问题。复制为两个实际文件后，我将 control_duplicate 与 edition_hint 都设为 confirmed，备注为 verified holdings。交换文件顺序，两组都保留决定；给其中一份的同一条记录增加没有参与匹配的本地馆藏字段 590$a 后，两组都标成 changed，旧备注仍可读取。该行为契合“馆员依据哪些原始记录作过判断”的工作流。[OCLC 原件](https://github.com/marc4j/marc4j/blob/1096f502a262d382df5e847d82a8522234fbf4a6/test/resources/OCLC_814388508.xml) · [缺子字段代码原件](https://github.com/marc4j/marc4j/blob/1096f502a262d382df5e847d82a8522234fbf4a6/test/resources/chabon-missing-subfield-code.xml)

## P13 的来源与选取预算

从 UD English-Atis 固定提交逐一下载 README、许可及 train/dev/test，将三份本地 gzip 解压后与远端逐字节比较。五件全部相同并符合 data/SHA256SUMS。直接计数得到训练 4,274 句/48,655 词，开发 572/6,644，测试 586/6,580。上游 README 的 4,224 与实际训练文件不同，项目数据卡已说明。发布物保留数据贡献者及 CC BY-SA 4.0；项目标明语料、权重、代码各自适用的授权。[上游固定树](https://github.com/UniversalDependencies/UD_English-Atis/tree/2576468e38f0435fc1b1c6e9c496275ed659324c) · [上游许可](https://github.com/UniversalDependencies/UD_English-Atis/blob/2576468e38f0435fc1b1c6e9c496275ed659324c/LICENSE.txt)

`python3 -B tagger.py evaluate evidence/model.json.gz data/en_atis-ud-test.conllu.gz --review-budget 100` 与 evidence/v3-budget100.json 逐字节相同。另将测试文件逐句只提取整数词的 FORM，保留独立 (句号, 词号) → 金标 UPOS 查找表；用实际 `tagger.py queue MODEL TEXT --limit 100 --worksheet` 检查按分差排出的 100 行。建议与金标不符的有 38 行，覆盖原始 70 错中的 54.29%；其余 6,480 词有 32 错。第 100 项分差为 4.67477135，追加第 101 项（4.79121365）会多捕获一错。38% 指被选中词元的错误比例。该单一模型、预分词航空问询样本上的离线计数不足以估计人工耗时、实际纠错率、另一领域或另一个 K 的捕获率。资料只将均匀抽样写为数学期望；零完全重复句仍允许近重复问询模板。文案的外推范围合适。

## P16 的力学与时序

在二维铰接、小位移、线弹性、EA>0、同一组零位移约束这些条件下，矩形六杆有五个自由平衡方程。去除一根对角杆仍构成稳定的双三角形，所以冗余为一。给删杆单位张力得到的自平衡力 n，使全部平衡解可写为 N₀+Xn。沿此方向令 ΣN²L/(2EA) 对 X 的导数为零，就是被释放方向的变形相容条件；二阶导数 Σn²L/(EA)>0。由 K 的对称性有 F₁·u₂=F₂·u₁，由节点平衡和杆变形相容有 F₁·u₂=ΣN₁ΔL₂。交叉项可为负。自工况最终力与最终位移的点积为 2U；缓慢由零线性加载所作的实际功为 U。这些等式适用于同一个约束、材料与结构，资料没有引申到屈曲承载力。独立查阅了 MIT 的刚度对称与互等功推导、Temple 教材的基本结构选择与相容条件，并对照项目的 panel_benchmark.py、模型与网格输出。[MIT Engineering Mechanics for Structures，第 5 章 §5.4.3](https://web.mit.edu/emech/admin/OldFiles/dontindex-build/full-text/emechbk_5.pdf) · [Temple Structural Analysis，第 10 章](https://temple.manifoldapp.org/read/structural-analysis/section/c3e0165f-93c7-4649-95b5-0adf5db3f9bc)

`python3 -B panel_benchmark.py > ../re-panel.csv` 后 `cmp ../re-panel.csv evidence/v3/panel-grid.csv` 完全相同。27 个工况中力法最大杆力误差 7.1623×10⁻¹² N、最大 |F·u−2U| 4.1079×10⁻¹⁵ J。该对照确实走标量节点平衡与余能求导，未调用位移法中的装配。增加 AC 面积导致其轴力在指定三档截面、三种跨度和 east 荷载下逐档增加；这一观察仅支持给定设计。

**独立的仿射应变工况。** 取 3×4 m 矩形，左下铰、右下竖向滚支；四边的 EA 按基础模型，AC 与 BD 面积分别改为 75、125 mm²，E=200 GPa。分别指定兼容场 u₁=(2×10⁻⁵x,0)、u₂=(0,−3×10⁻⁵y)。我用几何方向 c,s 从 N=EA(εₓc²+εᵧs²) 算出每根杆的目标力，按端点分配等大反向投影作为输入载荷，并调用 `python3 -B lattice.py - --work x y`。两工况最大位移差分别 6.78×10⁻²¹ 和 1.44×10⁻²⁰ m，最大杆力差 2.17×10⁻¹⁴ 和 1.14×10⁻¹³ N。此构造的交叉功只有斜杆贡献，解析值为 (2×10⁻⁵)(−3×10⁻⁵)×5×(0.6×0.8)²×200×10⁹×(75+125)×10⁻⁶=−0.027648 J。CLI 的三条路径最大相差 3.47×10⁻¹⁸ J。

**预注册时序的证据限制。** 原始登记平台提交 40653bc1 可确认研究方向、风险、解析桁架与虚功核验在实现前已登记。V1 的精确三角形网格、容差和结论在 f52a82cb 一同入库。对于 V3，独立 V1 评审 4b38d0fe 已提出交叉对角杆、同一组基准荷载以及能量/互等功后续检查。方案和输入的 SHA-256 校验均通过；工作目录时间记录约为 02:13:36 UTC，基准程序与网格结果约为 02:15:05 和 02:15:11。作者也在求值前报告已锁定。该消息未载入摘要字符串，V3 方案、哈希及 27 行结果首次一同进入 Git 的提交为 870383fa。由此可以独立复算阈值、确认输入和报告的一致性；“最初两轮完整判据经外部时间戳预注册”的表述缺少独立证据。项目负责人及汇总者应沿用此限定。

另外的斜四边形留出采用单独的已提交、先推送后交予求值的协议 272c2b749f4b0be93661198a4a212e42cd895eed，指定 24 个工况、144 个杆力和容差。这为该新实验提供独立的事前记录。该实验的数值结论由承担它的复现评审单独记录。[独立留出协议](truss-holdout-protocol.md)

本评审未改动项目代码、候选证据或 Git 状态记录。
