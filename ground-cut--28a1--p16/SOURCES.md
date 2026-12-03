# 依据与对照

三份 PDF 已在 2026-12-03 实际下载、提取文本并核读相关页。另将 IIT Bombay 第 19 页渲染放大，核实冠顶边、基脚和叉枝的颜色。本目录收录自写的边表、程序和观测；可用下列页码及 SHA-256 复查下载版本。

|材料|实际观察|落实与差距|
|---|---|---|
|[Tom Davis, Hackenbush (2011)](https://webdocs.cs.ualberta.ca/~hayward/cgt/asn/hackenbush.pdf)|第 1–2 页先给正常玩法、颜色和地面可达规则，再剪连结两三角的蓝段，让其上三角与相连回环一同掉落。随后给出 +1/2、+1/4 的例局，并解释最简数与中点的差别。|CLI 显示每一刀主动剪边和被动掉边，带冠例可先保留回路上方的边，再一刀剪空。BR/BRR 与讲义数值对照。讲义含整班活动与更复杂的图形题，本项目提供可指定 ID 的小图复算。|
|[IIT Bombay, IE619 (2025)](https://www.ieor.iitb.ac.in/sites/default/files/LectureNotesCombGameIE619_Spring2025_OrganizedSections5April_0.pdf)|第 18 页介绍红蓝着法与接地；第 19 页图 4 从左到右可读出 B、R、BR、R 上接两个并列 B、BRB、R 托起蓝蓝红三角。这六项涵盖枝、叉、有环图。|测试独立输入六幅图的拓扑，逐一与图中印刷值 **1、−1、1/2、−1/4、3/4、−1/2** 对照。另对每副图的完整可达局面核证。图下文字对最后一项写 G − 1/2 ∈ P，与同页图值的符号不一致，因此采用可直接从着法复核的图值。第 7 节还涉及一般 zugzwang 博弈，本项目只处理红蓝接地图。|
|[E. R. Berlekamp, ERL-M360 (1972)](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1972/ERL-m-360.pdf)|报告印刷页 −3− 到 −4− 的四条 L/R 转换规则，首段用一进制、异色后的尾段二进制并补终结 1。长 4 的表列 LRLR=5/8、RLLR=−3/8 等。|在 experiments.short_stalk 中以 B=L、R=R 的约定另写编码，完全绕开开区间、剪图及记忆表。穷举所有长度至 9 的单茎。该规则可给任意有限长度的茎编码，但不能直接给带环、分叉图求值。|

三个版本的 SHA-256 顺序同上。

```text
2b08cfe90aaf82a023a19cb58d39ef22cc204b3e4903f428a08f5be92c456a51
dbd3a75765a9f807267fd5afe72c52c5cafdb5fc39efee464b01907eb6ab89c3
682c35ec099deafdf378aa9f3e18a8f1b2c293287312590ff1af2e760a0f0427
```

教学需求的依据是 Davis 的课堂练习建议和 IE619 对叉、环不同局值的示例。尚无课堂用户测评。已知相关项目 pinbreak 与 kayles-stage 计算无偏游戏的 Grundy 值，faultline-duel 处理受限拆堆；这里建模了分色行动权、可达性和有符号二进分数。

独立评审另行从 Berlekamp 原报告第 3 节图 1 的配套计算读出 LRL、LLRRL、RLLL、RR。V3 将这四项各自从地面向上录成 [14 条边的输入](examples/berlekamp-four.json)。按短茎公式，四项是 3/4、11/8、−1/8、−2，相加为 0。求解器直接枚举联合局面，得到 360 个状态；这也等于四茎可保留长度的组合数 4 × 6 × 5 × 3。完整左右选项见 [运行结果](demo/four-stalks.txt)。
