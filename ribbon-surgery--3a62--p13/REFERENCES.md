# 参考与对照

2026-12-02 实际阅读下列三项一手资料的在线正文。2026-12-03 查阅上游许可，并通过普通命令行重做三个有具体半边名的例子。运行使用 Python 标准库；SageMath 与 surface-dynamics 的文档输出是外部固定答案，未在本环境安装运行这两个系统。原始轮序、预期、实测与命令见 [逐项回放](evidence/reference-replay.json)。

| 来源 | 实际对照 | 本项目与来源各自的范围 |
|---|---|---|
| Pablo Portilla，SageMath《Ribbon Graphs》模块（2016） | 单孔环面 theta 图，收缩配对 (3,4)，文档与本项目都得到轮序 (1,6,2,5)，边界数 1、亏格 1。文档用第 k 个配对指定边，并展示继续收缩环会抛出异常。 | 本项目用边名做拓扑环收缩，输出分裂的两个有向区间；Sage 另有同调基、约化及与奇点相关的构造。模块源码标明 GPL-2.0-or-later。 [文档](https://doc.sagemath.org/html/en/reference/discrete_geometry/sage/geometry/ribbon_graph.html) · [源码与许可](https://raw.githubusercontent.com/sagemath/sage/develop/src/sage/geometry/ribbon_graph.py) |
| flatsurf，surface-dynamics 0.7.0《FatGraph》 | 按其编号配对 0–1、2–3、4–5，重放 vp02 的 contract_edge(4)；得到文档的单顶点轮序 (0,2,1,3)。另核对文档的双对偶恒等测试。 | 该库还支持分面、翻边等可变对象操作。本项目用独立文件按原半边复核操作；同一图可跨进程传递且可固定外部计划。仓库标记 GPL-2.0。 [文档](https://flatsurf.github.io/surface-dynamics/topology/fat_graph.html) · [仓库](https://github.com/flatsurf/surface-dynamics) |
| Sergei Chmutov，《Partial duality for ribbon graphs》，2024-02-10，§4 | 原文给三角形的单边 (3,4) 局部对偶轮序 (1,6)(2,4,5,3)。从论文结果抹去 3、4，得到拓扑收缩的 (1,6)(2,5)。直接运行本项目 contract 得到相同的两条轮序。 | 论文给出局部对偶、非可定向的旗标表示与亏格公式。本项目复核器对选中的一边交换后继并消去两个半边，一般局部对偶未作为独立命令开放。论文条目所附许可为 CC0 1.0。 [§4 正文](https://arxiv.org/html/2402.06980v1) · [作者、日期与许可](https://arxiv.org/abs/2402.06980) |

**公开可观察的问题。** Sage 文档中的命令将边表示为配对序号，约化到全环时终止；surface-dynamics 文档的检查示例在同一会话内调用两次 dual。由此推断，如果学习者要将多步具名手术交给同伴复核，原始半边、每一张新孤盘的来源、确切操作顺序都有用。本项目没有开展用户访谈。此批最近邻 Hemisphere Topology 的输入是网格/OBJ，主要检查取向；这里的输入是离散轮序，动作会改写组合嵌入。

**证据边界。** 两个交错方式的抽象图完全相同，边表基线无法分辨其亏格；圆盘/矩形的角点并查集能分辨。固定三条边的 720 个后继置换上，测试逐个比较了边界分区与手术恒等式。来源中的三个例子是有意挑选的固定答案，没有速度、覆盖率或易用性的比较结论。代码、练习、测试与文案由本项目编写；外部资料用于数学定义、许可核查和数值对照。
