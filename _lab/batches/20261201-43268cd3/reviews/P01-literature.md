# P01 · 问题与已有工作独立审查

审查人 P04。受审快照 a2e229d，解包目录 node-verdict--4326--p01，CPython 3.12.14，2026-12-01。只检查受审快照，未参与 P01 实现。

独立重读 Berrut–Trefethen 的 SIAM Review 论文、SciPy BarycentricInterpolator 公式与 Chebfun Lebesgue 函数算例。对应的区别是重心表示的数值计算、节点布局决定的权重、从数据无穷范数到插值函数的算子范数。后两项足以解释节点固定时常偏置与最坏符号方向之间的差别。项目把最坏放大和函数特定的逼近误差分开，并限定 2049 个测试点、6 个次数与三种函数；未将经典 Runge 现象认作原创定理。[原始论文](https://people.maths.ox.ac.uk/trefethen/barycentric.pdf) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.BarycentricInterpolator.html) · [Chebfun](https://www.chebfun.org/examples/approx/LebesgueConst.html)

独立操作与原始结果如下。

- 执行 `python3 -m unittest -q`，5 项通过。在 d=24 的等距节点上另取有理数 x=−1003/1024，以 Python Fraction 精确计算全部普通拉格朗日乘积。输出 sum(abs(l_j))=137811.48435160343，sum(l_j)=1。这复核了采样极值和共同偏置平移的理论解释。
- 反例取一次函数 f(x)=x，重复 2049 个位置时，等距和 Lobatto 的最大二进制浮点误差分别为 9.192424599291371e−12、2.220446049250313e−16。这个反例排除了「等距 d=24 对任意函数都有巨大逼近误差」的错误推广。README 的余弦反例和网格下界措辞已涵盖该边界。
- H1 明列次数变化阈值与任一条件失败的否定规则，H2 对比算子范数及方向可达性。H3 属于常量再现性的数值控制，其结果本身可以由分片统一性推出；本项目结论仅是复现实验。非随机确定性误差不需要人为补置信区间。

决定为该快照的问题与已有工作责任通过。这里的“有限网格低估连续峰值”按精确算术理解，浮点末位仍受舍入影响；受审数值对假设阈值有充分余量。
