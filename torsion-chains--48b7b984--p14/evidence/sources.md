# 三项优秀参照

资料读取于 2026-12-03。下列材料用于核对定义、结果或接口设计；分发包只含原创实现及自建的胞腔样本。

| 参照与定位 | 实际读到的能力 | 本项目落实、检验与差距 |
|---|---|---|
| Allen Hatcher, *Algebraic Topology*，§2.2，第 140–141 页，Cellular Boundary Formula。[Cornell PDF](https://pi.math.cornell.edu/~hatcher/AT/AT.pdf#page=149) | 胞腔边界系数来自附着映射投影到相应胞腔所得的次数。对于以边游走给出的二维附着，这个次数是有向经过次数。 | 输入保留附着词，并检查逐步连通性；环面交换子词有四步却给零列。只支持边游走描述的二胞腔，教材还处理更高维的附着映射。 |
| SageMath 10.10 参考手册，Chain complexes，`homology(generators=True)` 示例。[官方文档](https://doc.sagemath.org/html/en/reference/homology/sage/homology/chain_complex.html) | 教程把每个同调直和项和一条原链代表配对，Klein 瓶示例同时返回 C₂ 及自由项。构造器还能检查相邻微分复合为零。 | 证书的每个非平凡直和项都配原边代表，用独立矩阵重放核实。在有限阶查询上进一步给出原面的填充。Sage 涵盖任意次数、系数环与更多构造，本项目聚焦整数 H₁。 |
| SymPy 1.14.0，Matrix Normal Forms，整数 Smith 接口的示例，页面更新于 2025-04-27。[官方文档](https://docs.sympy.org/latest/modules/matrices/normalforms.html) | 文档中 3×3 矩阵得到正对角 1、10、30；所列 `smith_normal_form` 接口以主理想整环为前提，示例输出规范形矩阵。 | 在标准库中保留生成该矩阵的初等操作，原输入的系数可还原。V1 把文档矩阵作为已知数值复验。尚未提供符号系数、稀疏后端和大型矩阵性能。 |

高水平目标是让学生能从点、边、面逐级核算一个具体类的阶。V1 除经典空间的群结构外，还能指认原边上的生成环、实际填充面和最小倍数的整除条件；高维计算与一般系数环没有实测。
