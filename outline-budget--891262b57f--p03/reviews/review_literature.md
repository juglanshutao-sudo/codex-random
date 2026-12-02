# P03 独立审阅 R1 · 留出视点与网格证据

初审核查 `c9db846528c2d8929898a8c1620f673dc10e12c3` 的 PROTOCOL.md、geom.cpp、silhouette.py、evidence/geometry.zip、views.csv、meshes.csv、protocol.json 及 result.json。审阅者未参与实现。协议锁定 10% 减面预算、三种对照的独立校准、12 个测试模型和二项效应门槛。

**独立光栅与度量。** 从 geometry.zip 直接读 braid-1 三种 OBJ，用 source 包围盒中心与半径统一归一化。采用自己编写的 NumPy 双精度三角形半平面判别，在 384² 像素中心直接求不透明三角形并集；每四个样本中至少两个前景构成 192² 掩模。取四邻域边界，使用两棵 scipy.spatial.cKDTree 查询双向最近距离，将两向样本合并取第 95 百分位。该路径未调用项目 C++ 的 z-buffer 或距离变换。视点 6、12、28 的 (free, silhouette) 误差分别为 (5.00000, 5.83095)、(5.83095, 5.38516)、(5.89012, 7.00000) 像素，六项均与原始 CSV 相符。

**统计复核。** 从 views.csv 重算每个网格 24 个留出视点的均值。校准 free、curvature、spread 分别为 4.296462、4.579949、4.338988 px，故选 free。测试相对改善 0.198925%。每族三模型抽三次有 27 种有序结果，四族共有 531,441 种。将相同计数向量合并赋多项式权，直接枚举全部结果得精确经验分位区间 [−3.51794%, 4.72756%]，同样低于 +10% 注册门槛。这是固定四个族和三个受控参数变体的经验重抽，不是对全部三维资产的覆盖保证。

**R1-P03-1，视角解释，待复核。** 在正交投影下，相对两轴的二值剪影互为镜像。braid-1 的 ±X、±Y、±Z 三对翻转后像素差全部为零。换侧可以为不同可见三角形投票，但六个方向仅含三个独立的剪影几何。请在对六向训练证据作解释时说明。

**R1-P03-2，单例重建，待复核。** bench 循环使用 SEED + 全局模型下标。单例 compare 从零计数，导致 braid-1 单例使用表面种子 20261201，主表为 20261202。该例主表 free 双向归一化表面均值为 0.009394194354019048。几何和轮廓可重建，但同一命名网格无法直接由单例命令复现表面表格值。请使用相同的规范种子，或让用户传入表内 sample_seed。该问题不改变主表间种子配对。

文献及 README 待其独立提交。

**独立背景文献。** 已读 Garland 与 Heckbert 的作者页和论文摘要，证实二次误差与逐步顶点对收缩已有原始研究。另核对 Microsoft Research 的 Silhouette Clipping，已有工作利用给定视角的原模型轮廓改善粗网格渲染。当前“固定几何、固定锁点、评估未参与投票的视点”是具体实验问题。[Garland 与 Heckbert](https://www.cs.cmu.edu/~garland/quadrics/) · [Silhouette Clipping](https://www.microsoft.com/en-us/research/publication/silhouette-clipping/)

## 独立终审 · 2026-12-01 · 通过

R1 复核提交 `efcdd596e4351cc03fce1030203e28e9b51252a7`，用 Git 对象重建新旧两套独立目录。在 `c9db846` 与新版分别执行同一 braid-1 单例。旧版 free 行的种子 20261201、表面均值 0.00940773518，与基准不同；新版返回基准的种子 20261202、均值 0.00939419435。新版正文明确解释三对镜像轮廓与六次可见顶点投票。R1-P03-1、R1-P03-2 均已关闭。

重新运行三组相机迁移，cameras.json、meshes.csv、views.csv 和 result.json 与发布版逐字节一致，36 个 OBJ 中的成员内容也完全一致。独立探针按每实例 24 个视图重算组别，核对每个导出模型面数及每个顶点集合的交并比。相对无锁改善分别为 +0.19893%、−3.69369%、+0.51478%，退化 7、9、6 例。braid-1 的 31° 锁点为 1/191/369，误差 5.63156 px，比无锁 5.40769 px 大；67° 的三点均不同，误差 4.87562 px。样本内所选旋转的差异不能推出任意相机布局的优劣。

独立下载并重算 README 三份源码的 Git SHA：meshoptimizer `92763589` 第 478、541 行含逐顶点锁和简化接口，libigl `b1332d30` 第 16、81 行含 quadric 与折叠成本回调，Open3D `8fc0083b` 第 35、37 行含 cast_rays 与 t_hit。Lindstrom、Turk 的作者版原文以候选简化的图像差异衡量折叠成本，与本项目一次性选锁的区分准确。作者服务器对本机直接请求返回 403，作者 PDF 正文可由网页检索工具打开。[meshoptimizer](https://api.github.com/repos/zeux/meshoptimizer/git/blobs/92763589fb934252708d7b17b7e734303525e924) · [libigl](https://api.github.com/repos/libigl/libigl/git/blobs/b1332d30a4e1510ac5f47881a6e12d03258f6fcf) · [Open3D](https://api.github.com/repos/isl-org/Open3D/git/blobs/8fc0083bb645673587d544ea5d18a077f50cbf68) · [作者论文](https://faculty.cc.gatech.edu/~turk/my_papers/image_simp_tog2000.pdf)

终审签署：独立审阅 R1。以下单例命令也可分别在两个指定版本的项目目录执行，用 meshes.csv 的 sample_seed 和 surface 直接观察修正。

```sh
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1
python -B silhouette.py compare --family braid --variant 1 --out "$work/braid"
python -B transfer.py --out "$work/transfer"
cmp transfer-evidence/views.csv "$work/transfer/views.csv"
cmp transfer-evidence/meshes.csv "$work/transfer/meshes.csv"
cmp transfer-evidence/result.json "$work/transfer/result.json"
python -B reviews/P03-probe.py
```
