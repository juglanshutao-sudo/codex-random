# 实验室批次 20261202-b2cfc3913f

从项目目录执行表中的命令。点击作品名称可查看依赖、输入样例、来源与适用范围。

| 槽位 | 作品与类别 | 核心机制 | 运行与体验 | 状态与评审 |
|---|---|---|---|---|
| P01 | [衍射峰宽的双重来历](../../../bragg-breadth--b2cf--p01/) · 工程与科研 | 六峰配对试验，在 Cauchy 积分宽度的 Williamson–Hall 反演中分离角度跨度、随机误差和共同标样偏移。 | `python -B experiment.py replay --trial 0 --span 100 --strain 400 --bias 0` · [演示](../../../bragg-breadth--b2cf--p01/evidence/span-scan.png) | 完成 · 独立复验通过 · [评审](../../../bragg-breadth--b2cf--p01/REVIEW.md) |
| P02 | [抽样框顺序与消失的单位对](../../../pps-circuit--b2cf--p02/) · 工程与科研 | 固定清册顺序，折叠规模累计边界精确划分均匀起点，复原联合包含矩阵和 HT 设计方差 | `python pps.py --all --start 0` · [演示](../../../pps-circuit--b2cf--p02/output/results.json) | 完成 · 独立复验通过 · [评审](../../../pps-circuit--b2cf--p02/REVIEW.md) |
| P03 | [三角形分母与消失的拟周期](../../../dilation-period--b2cf--p03/) · 工程与科研 | 逐行精确数点，按分母余类恢复 Ehrhart 二次式，以系数见证求最小拟周期，穷举一格顶点扰动 | `python -B study.py inspect --grid 6 --move Cx+` · [演示](../../../dilation-period--b2cf--p03/REPORT.md) | 完成 · 独立复验通过 · [评审](../../../dilation-period--b2cf--p03/REVIEW.md) |
| P04 | [同意率相同的两组标注](../../../agreement-margins--b2cf--p04/) · 工程与科研 | 固定二元双评分者的同意数，精确枚举整数列联表与机会校正系数，用等价类分组查找严格反序及其最小证据。 | `python agreement.py bounds 3 2` · [演示](../../../agreement-margins--b2cf--p04/evidence/findings.md) | 完成 · 独立复验通过 · [评审](../../../agreement-margins--b2cf--p04/REVIEW.md) |
| P05 | [观测时刻地球定向表](../../../earth-turn-sheet--b2cf--p05/) · 实用软件 | 按 IERS 定长表逐参数选择 B/I/P 来源，将 UT1−UTC 通过 TAI−UTC 转为连续量并作日间插值，给每一曝光保留原始行、等级和快照摘要。 | `python sheet.py samples/finals2000A.daily samples/leap-seconds.list samples/exposures.csv --policy observed` · [演示](../../../earth-turn-sheet--b2cf--p05/evidence/handoff.csv) | 完成 · 独立复验通过 · [评审](../../../earth-turn-sheet--b2cf--p05/REVIEW.md) |
| P06 | [差点逐洞计分复核](../../../stableford-return--b2cf--p06/) · 实用软件 | 18洞正反向循环分配比赛差点，依据卡面状态复算积分并保留逐洞来源行 | `python3 stableford.py show demo/return.zip` · [演示](../../../stableford-return--b2cf--p06/demo/session.txt) | 完成 · 独立复验通过 · [评审](../../../stableford-return--b2cf--p06/REVIEW.md) |
| P07 | [接力分图公平性校样](../../../relay-map-proof--b2cf--p07/) · 实用软件 | 按阶段和路线族解析有序分图，保留有方向、可重复赛段的每次出现，按可比组汇总并对照基准，证书可从原始 IOF XML 重算。 | `python proof.py serve` · [演示](../../../relay-map-proof--b2cf--p07/demo/pine-proof.html) | 完成 · 独立复验通过 · [评审](../../../relay-map-proof--b2cf--p07/REVIEW.md) |
| P08 | [调香母液换算称量单](../../../scent-stock-sheet--b2cf--p08/) · 实用软件 | 按原浓度把称量克数分解成净香料和载体，经批量缩放后用新瓶浓度反解称量克数；比较内带载体与目标余量，若超量输出具体差额、材料贡献及当前库存下可达的最高净香料占比。 | `python -B stock_sheet.py` · [演示](../../../scent-stock-sheet--b2cf--p08/demo/weigh.txt) | 完成 · 独立复验通过 · [评审](../../../scent-stock-sheet--b2cf--p08/REVIEW.md) |
| P09 | [风旗弯道](../../../pennant-vector--b2cf--p09/) · 游戏 | 位移延续上一步速度。旗门按其纹向封住下一回合的一个加速度分量，高速跨门按线段交点先后依次判定。 | `python -m http.server 3000` · [演示](../../../pennant-vector--b2cf--p09/index.html) | 完成 · 独立复验通过 · [评审](../../../pennant-vector--b2cf--p09/REVIEW.md) |
| P10 | [木纹嵌片台](../../../veneer-pairs--b2cf--p10/) · 创作工具 | 用同一共享边标识配对底板孔和嵌片。用厚度与倾角估计横向偏移并与明确测量平面的切缝比较，翻转片层要同时翻转纹向和切侧；用独立试片图显示预测的缝隙或干涉。 | `python -m http.server 3000` · [演示](../../../veneer-pairs--b2cf--p10/index.html) | 完成 · 独立复验通过 · [评审](../../../veneer-pairs--b2cf--p10/REVIEW.md) |
| P11 | [一张纸的两岸](../../../two-torn-shores--b2cf--p11/) · 视觉与交互 | 原创渡口三联叙事。离散纤维阻力场中的手势约束最短路径生成共享断口，互补 RGBA 画片能合原，版谱可重演。 | `python -m http.server 8111 --bind 127.0.0.1` · [演示](../../../two-torn-shores--b2cf--p11/evidence/v3/departure-bend.png) | 完成 · 独立复验通过 · [评审](../../../two-torn-shores--b2cf--p11/REVIEW.md) |
| P12 | [影子搬运工 · Sundown Porters](../../../sundown-porters--b2cf--p12/) · 游戏 | 在八相逐拍旋转的院图上推动遮阳柱、等待和换影，按推后柱位检验落脚点是否连续两拍遮阴。 | `python -m http.server 8712 --bind 127.0.0.1` · [演示](../../../sundown-porters--b2cf--p12/demo.html) | 完成 · 独立复验通过 · [评审](../../../sundown-porters--b2cf--p12/REVIEW.md) |
| P13 | [运量对偶账 · Shipment Dual](../../../shipment-dual--b2cf--p13/) · 基础系统 | 消去合同下界，辅助最大流找可行基线或阻割；全图残量负环消除，导出逐弧可独立验证的整数对偶势。 | `python3 -B demo.py` · [演示](../../../shipment-dual--b2cf--p13/demo.py) | 完成 · 独立复验通过 · [评审](../../../shipment-dual--b2cf--p13/REVIEW.md) |
| P14 | [音列采石场 · Row Quarry](../../../row-quarry--b2cf--p14/) · 视觉与交互 | 双掩码补全锁音与有向音程，按可选变换群归并，保留符合模板的代表并编配两声部。 | `python3 -B quarry.py compare examples/faultline.json` · [演示](../../../row-quarry--b2cf--p14/examples/faultline/duet.wav) | 完成 · 独立复验通过 · [评审](../../../row-quarry--b2cf--p14/REVIEW.md) |
| P15 | [抄本枝谱 · Witness Bough](../../../witness-bough--b2cf--p15/) · 工程与科研 | 逐叶插边穷举无根二叉拓扑；多状态 Fitch 集合计分、严格共识分割与逐位删除重评；按边动态规划重建最简赋值并精确统计可变位置 | `python3 bough.py examples/river-ferry.csv` · [演示](../../../witness-bough--b2cf--p15/demo/river-ferry.txt) | 完成 · 独立复验通过 · [评审](../../../witness-bough--b2cf--p15/REVIEW.md) |
| P16 | [轮廓距离铸模 · Contour Field](../../../contour-field--b2cf--p16/) · 基础系统 | 解析二次曲线驻点搜索、有效填充边界选择与半开绕数扫描，输出单通道纹理及多尺度重建误差。 | `python -B contour.py bake examples/keel.json cast --size 48 --range 6 --proof 18 48 144` · [演示](../../../contour-field--b2cf--p16/demo/proof-plate.png) | 完成 · 独立复验通过 · [评审](../../../contour-field--b2cf--p16/REVIEW.md) |

[登记依据与分工](START.md) · [立项及参照](selection.json) · [备选池](candidates.json) · [仓库分类索引](../../catalog/README.md)

[批次实测、提交与交付记录](report.md)
