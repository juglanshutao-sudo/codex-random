# 20261201-a91b87 · 批次展厅

按槽位进入源目录。各项目的 README 说明操作方式、资料、证据和局限。状态根据规范元数据生成。

|槽位|项目|类别|核心机制|状态|运行、演示与评审|
|---|---|---|---|---|---|
|P01|热波测深实验|F|复正弦投影及截距拟合反演半无限体热波，两种估计与已知真值对照|独立审查与改进中|[源码](../../../thermal-lockin--a91b87--p01/) · [演示](../../../thermal-lockin--a91b87--p01/evidence/spacing.png) · [评审](../../../thermal-lockin--a91b87--p01/reviews/README.md) · [使用说明](../../../thermal-lockin--a91b87--p01/README.md)|
|P02|回卷水表反演|F|模约束与物理速率上界枚举可行增量，比较默认单回卷解的可辨识区间|独立审查与改进中|[源码](../../../rollover-gauge--a91b87--p02/) · [演示](../../../rollover-gauge--a91b87--p02/evidence/recovery.svg) · [评审](../../../rollover-gauge--a91b87--p02/reviews/README.md) · [使用说明](../../../rollover-gauge--a91b87--p02/README.md)|
|P03|负荷曲线分段实验|F|固定段数的连续最小二乘分割与穷举预言机|独立审查与改进中|[源码](../../../step-budget--a91b87--p03/) · [演示](../../../step-budget--a91b87--p03/evidence/comparison.png) · [评审](../../../step-budget--a91b87--p03/reviews/README.md) · [使用说明](../../../step-budget--a91b87--p03/README.md)|
|P04|冷热页迁移实验|F|差额阈值迟滞、双向计费和损益平衡点|独立审查与改进中|[源码](../../../tier-turn--a91b87--p04/) · [演示](../../../tier-turn--a91b87--p04/evidence/sensitivity.csv) · [评审](../../../tier-turn--a91b87--p04/reviews/README.md) · [使用说明](../../../tier-turn--a91b87--p04/README.md)|
|P05|转账批次对账簿|C|分层精确十进制核对笔数、币种与控制和|研发验证通过|[源码](../../../sepa-tally--a91b87--p05/) · [演示](../../../sepa-tally--a91b87--p05/evidence/demo.txt) · [评审](../../../sepa-tally--a91b87--p05/reviews/README.md) · [使用说明](../../../sepa-tally--a91b87--p05/README.md)|
|P06|光盘路径双账|C|按逻辑块与父序号解码大小端路径表并交叉核对目录项|独立审查与改进中|[源码](../../../disc-pathbook--a91b87--p06/) · [演示](../../../disc-pathbook--a91b87--p06/evidence/session.txt) · [评审](../../../disc-pathbook--a91b87--p06/reviews/README.md) · [使用说明](../../../disc-pathbook--a91b87--p06/README.md)|
|P07|地物索引修复台|C|以大端 16 位字偏移走查记录、核对 100 字节混合端序首部|研发验证通过|[源码](../../../shape-offset--a91b87--p07/) · [演示](../../../shape-offset--a91b87--p07/evidence/swapped.json) · [评审](../../../shape-offset--a91b87--p07/reviews/README.md) · [使用说明](../../../shape-offset--a91b87--p07/README.md)|
|P08|朗读时钟簿|C|解析顺序 SMIL 音频片段、源时间到书内播放时间双向映射|独立审查与改进中|[源码](../../../smil-clock--a91b87--p08/) · [演示](../../../smil-clock--a91b87--p08/evidence/excerpt.json) · [评审](../../../smil-clock--a91b87--p08/reviews/README.md) · [使用说明](../../../smil-clock--a91b87--p08/README.md)|
|P09|山脊邮差|B|天气预告、体能与携重约束、岔路投递和种子重放|研发验证通过|[源码](../../../cairn-courier--a91b87--p09/) · [演示](../../../cairn-courier--a91b87--p09/evidence/comparison.png) · [评审](../../../cairn-courier--a91b87--p09/reviews/README.md) · [使用说明](../../../cairn-courier--a91b87--p09/README.md)|
|P10|回声地砖|B|回声给出各方向到墙距离，观察更新候选位置并向出口行动|独立审查与改进中|[源码](../../../echo-tiles--a91b87--p10/) · [演示](../../../echo-tiles--a91b87--p10/evidence/desktop.png) · [评审](../../../echo-tiles--a91b87--p10/reviews/README.md) · [使用说明](../../../echo-tiles--a91b87--p10/README.md)|
|P11|黑地摇版|A|空间排斥排布、按色调逐层削点形成减法铜版图像|独立审查与改进中|[源码](../../../mezzotint-field--a91b87--p11/) · [演示](../../../mezzotint-field--a91b87--p11/edition/edition.pdf) · [评审](../../../mezzotint-field--a91b87--p11/reviews/README.md) · [使用说明](../../../mezzotint-field--a91b87--p11/README.md)|
|P12|词梯排题室|D|词图按位置索引、最短路径数与歧义见证|独立审查与改进中|[源码](../../../ladder-atelier--a91b87--p12/) · [演示](../../../ladder-atelier--a91b87--p12/README.md) · [评审](../../../ladder-atelier--a91b87--p12/reviews/README.md) · [使用说明](../../../ladder-atelier--a91b87--p12/README.md)|
|P13|寄存器着色工作台|G|活跃变量不动点、干涉图和显式溢出分配|独立审查与改进中|[源码](../../../live-range--a91b87--p13/) · [演示](../../../live-range--a91b87--p13/evidence/loop-k2.txt) · [使用说明](../../../live-range--a91b87--p13/README.md)|
|P14|弱键堆实验机|G|强边闭包与 ephemeron 键可达条件的最小不动点，区分弱引用和自支撑环|独立审查与改进中|[源码](../../../weak-key-heap--a91b87--p14/) · [演示](../../../weak-key-heap--a91b87--p14/evidence/demo.txt) · [评审](../../../weak-key-heap--a91b87--p14/reviews/README.md) · [使用说明](../../../weak-key-heap--a91b87--p14/README.md)|
|P15|缺文补字台|E|平滑字符 n-gram 与受约束的双向候选评分，提供候选来源与相对分数|已登记|[源码](../../../lacuna-type--a91b87--p15/)|
|P16|玻璃雨记|A|液滴沉积、碰并守恒、重力脱钉与残留水迹场驱动分镜|已登记|[源码](../../../rain-on-glass--a91b87--p16/)|

[立项选择与环境](discovery.md) · [登记与换题记录](coordination.md) · [全仓索引](../../catalog/README.md)
