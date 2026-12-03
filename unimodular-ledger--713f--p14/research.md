# 三个实现怎样处理同一问题

| 实现与核读范围 | 具体观察 | 本项目采用的做法及局限 |
|---|---|---|
| SymPy 1.14.0 的 `sympy.polys.matrices.normalforms._smith_normal_decomp`，本机实际阅读源码并调用公开 Smith 接口对照 300 个矩阵 | 代码用扩展欧几里得合并，递归处理余块，再修补相邻因子的整除关系。分解接口可返回左右变换，单取不变因子的调用无需维护两份基。 | 采用 D=UAV 的方向，对照不变因子而非具体 U、V（换基并不唯一）。把操作拆成便于手算的交换、取负、整倍相加，代价是记录更多步骤。[源码](https://github.com/sympy/sympy/blob/1.14.0/sympy/polys/matrices/normalforms.py) |
| SageMath 稠密整数矩阵 `smith_form` 的文档与实例 | 对 3×2 输入演示 U 为 3×3、V 为 2×2，直接核算 U A V。文档还有 2×0、0×2、0×0 输入，以及仅需不变因子时较快的接口。 | 输入设计保留空矩阵列数，使用独立形状检查及零阶单位矩阵。教学命令始终生成完整证书，具有额外时间成本。[整数矩阵与示例](https://doc.sagemath.org/html/en/reference/matrices/sage/matrix/matrix_integer_dense.html#sage.matrix.matrix_integer_dense.Matrix_integer_dense.smith_form) |
| FLINT 的稠密整数 Smith 形 API 和算法说明 | 区分对角形标准化、一般矩阵算法，以及给定模数的非奇异方阵算法。对角元仍需 gcd/lcm 调整才有整除链。 | 将已对角但未满足整除关系的 `diag(6,10)` 立为第一轮压力样例，固定主元前检查整个余块。保留完整操作带以说明如何将对角形规范化。未实现大规模的模方法。[Smith 形算法说明](https://flintlib.org/doc/fmpz_mat/snf.html) |

## 版本实测

- V0 用固定二维案例检查普通对角化给出的结果。6、10 的 gcd、lcm 为 2、30；右端分别测试有解与无解，保留有界穷举和原坐标整除证明。[实验脚本](evidence/v0.py) · [输出](evidence/v0.txt)
- V1 在 625 个所有系数为 −2 到 2 的二阶方阵、180 个固定种子矩形矩阵上，将输出因子与逐阶子式最大公约数独立比较。另测 151 位整数、零维、零矩阵、矛盾零行、余数障碍、完整解格和伪造证书。三个样例从 CLI 进入，再将导出证书交给独立程序读取。运行数据见[原始测试输出](evidence/v1-tests.txt)。
- 本机另用 SymPy 1.14.0 交叉计算了 300 个矩阵，核对所有不变因子。其余两个参照为对官方技术材料及实例的核读。[交叉核对输出](evidence/sympy.txt)
