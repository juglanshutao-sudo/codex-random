# 数学参照与验收目标

查阅于 2026-12-03。下面三份资料分别给出运算契约、可逐项比对的通用算例和独立整数公式。程序只使用 Python 标准库。

| 参照 | 可借鉴的具体设计 | V0 的缺口与 V1 验收目标 |
| --- | --- | --- |
| [FLINT 3, fmpq_poly：power series reversion / division](https://flintlib.org/doc/fmpq_poly/index.html) | 在有理数上以模数 xⁿ 表述回代；乘法逆需要非零常数，复合逆需要零常数和非零线性项 | 把两种逆分成独立操作，接受分数输入；给出双向余数，对非法常数给出可操作的诊断。 |
| [SageMath, Power Series Methods, revert](https://doc.sagemath.org/html/en/reference/power_series/sage/rings/power_series_poly.html#sage.rings.power_series_poly.PowerSeries_poly.revert) | 示例 2x+3x²−x⁴+O(x⁵) 给出四个分数系数，同时计算 f(g) 与 g(f)。所得逆精度受原序列约束。 | 用此例作金标准；允许学习者降低目标精度；超出可知阶数给出明确错误。新增逐阶线性方程，可重放每一行。 |
| [OEIS A000108，Catalan 数](https://oeis.org/A000108/internal) | 记录 Cₙ=binom(2n,n)/(n+1)，其下标从 0 开始。 | V0 的二次卷积仅有固定列表；用闭式独立验证到更高阶，明确逆的 xᵏ 项对应 Cₖ₋₁。 |

三项比较仅涉及上表的数学契约与示例。这里采用便于检视的三角递推，不对比大阶数算法的计算速度。
