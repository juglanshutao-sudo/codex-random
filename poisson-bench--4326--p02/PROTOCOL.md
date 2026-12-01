# Poisson Bench 实验约定

登记前已将下列预测及失败阈值发送给批次协调者。单位为无量纲，浮点为 IEEE 双精度。作者负责 P02 的实现，独立审查由批次协调者安排。

## 预先声明的主试验

在矩形 [0,1.5] × [0,1] 上解 −Δu=f，四边固定为零。令 φpq=sin(pπx/1.5)sin(qπy)，连续真解为 φ11 + 0.2φ32。取其解析负拉普拉斯作连续源，网格区间数依次取 (12,8)、(24,16)、(48,32)。从零开始，逐扫检查内点残差，达到 ||f−Au||∞/||f||∞ ≤ 1e−10 时停止，最多 30000 扫。Jacobi 读取整张旧网格；SOR 采用先 y 后 x 的字典序原地更新，ω 根据矩形 Jacobi 谱半径选取。每扫完整更新所有内点，两法采用同一检查时机和算子。

1. H1：三张网格上的 SOR 内点更新数均至多是 Jacobi 的 50%。任一超限或任一未收敛即反驳。
2. H2：两法相邻网格的连续真解最大误差阶 p=log₂(E粗/E细) 均在 [1.7, 2.3]。任一超限或未收敛即失败。
3. H3：主问题在 24×16 的同一 SOR 设置下，从容差 1e−3 收紧到 1e−10，松/紧终残差比至少 1e5，松/紧连续真解误差比小于 2。任一条件不成立即反驳。
4. 预设反例：保持 24×16 与初值，改为单一 φ12,8。该频率在两个坐标的 Jacobi 特征值均为零，预测一遍达到 1e−10，并观察 SOR。此处比较的是求离散方程的成本，网格每波仅四个采样区间。
5. 外部条件检查：另测 24×32 非等步长矩形，使用带 h 的谱半径公式。它独立列示，不参与三个主判据。

## 参照与具体目标

- 读 Barrett 等《Templates for the Solution of Linear Systems》§2.2 的算法与扫序说明。按定义分别实现整场旧值更新和原地外推，给出每步更新数。资料覆盖广泛的线性代数问题，本实验仅处理特定五点算子。[Netlib](https://netlib.org/templates/templates.html)
- 读 NTNU《Numerical Methods for Engineers》§6.4 的 Poisson 迭代、停止标准和非等步长谱半径公式。用理论 ω 形成不依赖测后调参的基线并加一组非等距网格。[NTNU](https://leifh.folk.ntnu.no/teaching/tkt4140/._main057.html)
- 读 Jørgen S. Dokken 的 FEniCSx 教程“Error control: Computing convergence rates”中真解、误差以及逐次加密的方法。借鉴验证方法，直接比较网格点上的误差，并用正弦特征模态构造第二把独立标尺。[FEniCSx](https://jsdokken.com/dolfinx-tutorial/main/chapter4/convergence.html)

上述为文档对照。没有运行三个参照的软件，也没有提出通用性能领先的命题。
