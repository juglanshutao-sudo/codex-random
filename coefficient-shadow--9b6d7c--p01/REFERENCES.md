# 资料对照

1. Hatcher 的例 2.50 把实射影空间的交替边界 0、2 换到不同特征，定理 3A.3 明确指出低一维 Tor 的位置。本项目从原始边界矩阵作有限域消元，再独立列出三个贡献核对。例 2.40 提供由附着次数构造 Moore 空间的依据。[Algebraic Topology，例 2.40、2.50、定理 3A.3](https://pi.math.cornell.edu/~hatcher/AT/AT.pdf)
2. SageMath 的 GenericCellComplex.homology 文档列出 RP² 的整数与二元域结果，并区分默认约化同调和 reduced=False。本项目采用普通同调，连通曲面零维保留一个自由生成元。Sage 处理大复形时使用消元；此处以小矩阵子式提供可检查的整系数证据。[SageMath 参考文档，homology](https://doc.sagemath.org/html/en/reference/topology/sage/topology/cell_complex.html#sage.topology.cell_complex.GenericCellComplex.homology)
3. Laurentiu Maxim 的例 3.2.2 给出克莱因瓶的多边形字 aba⁻¹b，例 5.3.17 从两条莫比乌斯带用 Mayer–Vietoris 推导整数同调。将该字中的边计数得到 (0,2) 列向量，可把不同推导的一阶同调 Z ⊕ Z/2 用作固定基线。[Algebraic Topology: a comprehensive introduction，例 3.2.2、5.3.17](https://people.math.wisc.edu/~lmaxim/topbookf.pdf#page=98)
