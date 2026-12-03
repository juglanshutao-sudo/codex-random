# 参照阅读与本实验的差距

1. NIST Matrix Market 的 **Lauchli Matrix** 记录 (n+1)×n、顶行全 1、下部 μI 的生成方式，并追溯到 P. Läuchli (1961)。本实验用这个定义生成每个输入，借其解析奇异值绕开显式形成近奇异正规矩阵造成的测量误差。该条目举的是最小二乘问题，单一矩阵族无法代表一般稠密数据。[NIST 条目](https://math.nist.gov/MatrixMarket/deli/Lauchli/information.html)
2. Giraud、Langou、Rozložník、van den Eshof (2005)，**Rounding error analysis of the classical Gram-Schmidt orthogonalization process**。定理 1 讨论 CGS 在正规方程数值非奇异前提下的二次条件数上界，定理 2 要求数值满列秩，给出两遍 CGS 的精度级正交性界。图 1 用指定奇异值的矩阵扫描条件数。这里在一个结构族上并列给出重构和正交缺陷，用单、双精度检查越线阈值；Frobenius 与谱范数的阈值会随维度而异，曲线斜率不用于验证这些定理。[论文全文](https://www.stat.uchicago.edu/~lekheng/courses/31060w14/GLRV.pdf)
3. LAPACK 的 **DGEQRF** 列出实 QR 的因子布局，以及通过基本反射矩阵乘积表示 Q 的做法。主程序按此表示自行生成薄 Q、R，以便仅靠标准库运行。开发环境另外调用 SciPy 的 s/d 版本做数值交叉检查。本实验衡量分解质量，未测运行速度、缓存、分布式通信或优化内核吞吐。[LAPACK 例程](https://netlib.org/lapack/explore-html/d0/da1/group__geqrf_gade26961283814bb4e62183d9133d8bf5.html) · [SciPy 接口](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.qr.html)
4. Giraud、Langou、Rozložník 的 CERFACS 报告对逐列的两遍投影与整组列重复分解作了区分。引言式 (1.1)、(1.2) 和紧随其后的系数累加式可用来逐行核查 CGS2；论文边界要求数值非奇异。本实验只实现固定遍数，点积计数不足以选择并行机上的最快实现。[CERFACS TR/PA/02/33](https://cerfacs.fr/algor/reports/2002/TR_PA_02_33.pdf)
