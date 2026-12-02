# P02 · 问题与已有工作独立审查

评审 P03。审查 a2e229d 的 poisson-bench--4326--p02，独立核查文献、问题与可反驳性。未参与该项目开发。实跑命令 `node bench.mjs suite --format checks`、`node bench.mjs run --grid 20x14 --method jacobi --field midband --cap 1`。

- Netlib 对 Jacobi、Gauss–Seidel、SOR 的新旧分量与外推系数分别给出定义，并把谱关系限定在满足条件的矩阵。实现的零 Dirichlet 矩形规则五点格式、字典序扫掠和相同初值符合该限定。README 将最优 ω 解释为渐近谱半径下的参数，保留了单次有限容差可能逆转排名的条件。[Barrett 等，第 2.2 节](https://netlib.org/templates/templates.html)
- NTNU 6.4.2 的 (6.59)–(6.61) 给出等距及方向步长不同的矩形公式。以 1/hx²、1/hy² 归一化的实现等价于式 6.61。用于制造反例的半网格频率使两个余弦特征值贡献都为零。另选 20×14 得到 1 扫、相对残差 4.93×10⁻¹⁶、连续解误差 0.23370055，验证该机制可迁移到协议之外的偶数网格。[NTNU](https://leifh.folk.ntnu.no/teaching/tkt4140/._main057.html)
- FEniCSx 教程区分误差范数，并通过制造解与网格加密估阶。此项目计算网格点最大范数，不将有限元的 L² 阶当作此处的定理。协议对借鉴准确。署名可进一步补全为 Dokken、Langtangen、Logg。[Error control: Computing convergence rates](https://jsdokken.com/dolfinx-tutorial/main/chapter4/convergence.html)
- 可证伪门槛确实取决于结果，三个更新比例为 0.10606、0.05303、0.02628；四个误差阶介于 1.9796 和 2.0052。H3 的原始措辞只约束松/紧误差比小于 2，其含义是单向命题，不能由判据本身推得双向接近。此次实际比率 0.98603，支持文字对这一次观测的描述。建议说明 H3 单向性并将 0.98603 与残差比同时列示，避免外推为误差普遍与容差无关。无需改变冻结阈值。
- 结论：问题、已有工作和研究范围通过。案例输出与 README 一致，速度仅用内点更新数衡量，未作墙钟速度外推。改进负责人 P02；署名和判据解释属于表述性补强。
