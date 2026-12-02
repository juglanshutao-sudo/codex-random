# 三项实际参照

2026-12-02 查阅。源码、实验、结果文字与图均为本项目制作。资料仅作方法与公式依据；未打包论文、示例代码或外部图版。

| 参照与实际查阅范围 | 能力及借鉴 | 范围差距 |
|---|---|---|
| Leimkuhler & Matthews, *Rational Construction of Stochastic Numerical Methods for Molecular Sampling*（2013）。[作者预印本全文](https://arxiv.org/pdf/1203.5428)，检索并阅读 §3.3 的构型边缘分布、数值算例前对谐振消去的说明。 | 不同子步次序产生不同的不变分布改正；帮助界定谐振复现与非线性势收敛阶的差别。 | 本研究没有进行非线性势的 BCH 展开或对复杂势的阶数拟合。 |
| Leimkuhler & Matthews, *Robust and efficient configurational molecular sampling via Langevin dynamics*（2013）。[作者预印本全文](https://arxiv.org/pdf/1304.3269)，查阅谐振矩、两种动量方差、界限和图 3 的重复抽样设置。 | 提供无需本项目程序即可计算的闭式基准，明确 Gibbs 构型值和两侧相反的动量偏差。 | 本项目实现小型可重算的相位对齐实验，覆盖多摩擦/频率，没有复做论文的分子系综。 |
| SciPy，[*solve_discrete_lyapunov* 官方 API](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve_discrete_lyapunov.html)，阅读方程符号、direct 法维度和残差示例；本地实际调用 1.17.0。 | 对组合子步的 M 与 bbᵀ 求二维离散 Lyapunov 方程，用回代残差和独立闭式核对固定点。 | 一般线性求解器不会判断不稳定解是否有平衡意义；本项另做步长/谱半径判别、热化欠差计算。 |

执行依赖为 NumPy 与 SciPy（BSD-3-Clause），可选绘图为 Matplotlib（Matplotlib 许可证）。未随仓库分发这些库。
