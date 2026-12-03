# 参照核验 · 2026-12-03 UTC

| 参照及阅读位置 | 借鉴与本次实测 | 范围差距 |
| --- | --- | --- |
| [MATLAB dmperm，Description 与 Tips](https://www.mathworks.com/help/matlab/ref/dmperm.html) | 文档给出了矩形粗区、良定区 SCC 与排列后的块上三角结构。本作采用适合从前往后读依赖的块下三角约定。验证脚本逐条检查 689 个可能的小输入中所有非零位置。 | 未执行 MATLAB，因而没有与专有实现作时间或排列逐元素对比。不同的有效置换可以同样正确。 |
| [SuiteSparse CXSparse，cs_dmperm.c](https://raw.githubusercontent.com/DrTimothyAldenDavis/SuiteSparse/dev/CXSparse/Source/cs_dmperm.c) | 读了 cs_bfs 的起点与转置方向，以及 cs_dmperm 的最大匹配、裁出良定区和 SCC 三个阶段。本作独立实现命名对象的图算法，提供最小顶点覆盖作为匹配上界证书。已将每一个小零型的结果同穷举比较。 | CXSparse 对压缩稀疏矩阵操作，支持大型稀疏线性代数工作流。本作使用 Python 对象，不声称具备等效资源开销。 |
| [Pothen 与 Fan，Computing the Block Triangular Form of a Sparse Matrix，尤其定理 2.2](https://www.cs.purdue.edu/homes/apothen/Courses/CS690/btf-toms-1990.pdf) | 论文给出了分区与最大匹配选择无关的性质。核查中利用所有最大匹配的并集得到良定区允许边，再以无向连通分量与产品的强连通块对照。 | 覆盖有界穷举和命名样例，没有复跑该论文的稀疏矩阵基准。 |
| [Pyomo incidence analysis 结构奇异性教程，版本 6.6.2](https://pyomo.readthedocs.io/en/6.6.2/contributed_packages/incidence/tutorial.dm.html) | 教程的八方程示例展示结构奇异，并公布了两个区域的全部成员。独立按其数学依赖整理为 flow-reference.json，改用 xA–xC、rho 以及四个流量名。复现得到 5 方程/4 变量的过定区域与 3 方程/4 变量的欠定区域，成员逐一核对。 | 本作接收已经整理好的关联表；Pyomo 可以由已有模型表达式提取依赖，并与求解器结合。 |

Pyomo 的公开示例给出了方程建模使用场景与可对照的结果。冷却回路、两组名称与故意增加的反馈依赖均为本批编写的教学输入。样例没有来自运行设备的测量值。文献和外部程序均未打包；许可证及依赖详见 README。
