# P03 独立审阅 R1 · 留出视点与网格证据

初审核查 `c9db846528c2d8929898a8c1620f673dc10e12c3` 的 PROTOCOL.md、geom.cpp、silhouette.py、evidence/geometry.zip、views.csv、meshes.csv、protocol.json 及 result.json。审阅者未参与实现。协议锁定 10% 减面预算、三种对照的独立校准、12 个测试模型和二项效应门槛。

**独立光栅与度量。** 从 geometry.zip 直接读 braid-1 三种 OBJ，用 source 包围盒中心与半径统一归一化。采用自己编写的 NumPy 双精度三角形半平面判别，在 384² 像素中心直接求不透明三角形并集；每四个样本中至少两个前景构成 192² 掩模。取四邻域边界，使用两棵 scipy.spatial.cKDTree 查询双向最近距离，将两向样本合并取第 95 百分位。该路径未调用项目 C++ 的 z-buffer 或距离变换。视点 6、12、28 的 (free, silhouette) 误差分别为 (5.00000, 5.83095)、(5.83095, 5.38516)、(5.89012, 7.00000) 像素，六项均与原始 CSV 相符。

**统计复核。** 从 views.csv 重算每个网格 24 个留出视点的均值。校准 free、curvature、spread 分别为 4.296462、4.579949、4.338988 px，故选 free。测试相对改善 0.198925%。每族三模型抽三次有 27 种有序结果，四族共有 531,441 种。将相同计数向量合并赋多项式权，直接枚举全部结果得精确经验分位区间 [−3.51794%, 4.72756%]，同样低于 +10% 注册门槛。这是固定四个族和三个受控参数变体的经验重抽，不是对全部三维资产的覆盖保证。

**R1-P03-1，视角解释，待复核。** 在正交投影下，相对两轴的二值剪影互为镜像。braid-1 的 ±X、±Y、±Z 三对翻转后像素差全部为零。换侧可以为不同可见三角形投票，但六个方向仅含三个独立的剪影几何。请在对六向训练证据作解释时说明。

**R1-P03-2，单例重建，待复核。** bench 循环使用 SEED + 全局模型下标。单例 compare 从零计数，导致 braid-1 单例使用表面种子 20261201，主表为 20261202。该例主表 free 双向归一化表面均值为 0.009394194354019048。几何和轮廓可重建，但同一命名网格无法直接由单例命令复现表面表格值。请使用相同的规范种子，或让用户传入表内 sample_seed。该问题不改变主表间种子配对。

文献及 README 待其独立提交。

**独立背景文献。** 已读 Garland 与 Heckbert 的作者页和论文摘要，证实二次误差与逐步顶点对收缩已有原始研究。另核对 Microsoft Research 的 Silhouette Clipping，已有工作利用给定视角的原模型轮廓改善粗网格渲染。当前“固定几何、固定锁点、评估未参与投票的视点”是具体实验问题。[Garland 与 Heckbert](https://www.cs.cmu.edu/~garland/quadrics/) · [Silhouette Clipping](https://www.microsoft.com/en-us/research/publication/silhouette-clipping/)
