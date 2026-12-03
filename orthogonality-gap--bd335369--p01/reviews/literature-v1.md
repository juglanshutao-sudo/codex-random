# P01 独立评审 · 问题与已有工作

评审人 /root/research_literature；批次 20261202-bd335369。评审冻结提交 `d48e44cf2d92abd3c45cb44c0be852e6b7fa931c`，从该提交的项目子树用 `git archive` 在独立 /tmp 目录解出并运行。结论为预注册的存在性判断及网格数值获支持。原始现象、输入族与再正交算法都有早期出处。

## 文献和计算对应

NIST 给出的矩阵正是顶行全 1、下方 μI 的 (n+1)×n 矩阵，并追溯到 Läuchli 1961 年关于最小二乘的工作。Giraud 等的式 (1)–(3) 分别是逐列的单次和两次正交投影，两遍的系数须相加。原文用谱范数，定理 1 的条件包括正规方程数值非奇异，定理 2 的两遍结论也有数值秩前提。本作的 max 元素与 Frobenius 范数、固定累加次序和 75 位重算，给出单一存储矩阵族的特定逐列见证。它们足以检验“重构验收会漏检”，不可从曲线读出任意矩阵的条件数临界值。[NIST 矩阵定义](https://math.nist.gov/MatrixMarket/deli/Lauchli/information.html) · [Giraud 等，Numerische Mathematik 101，第 89 页式 (1)–(3) 及定理 1、2](https://www.stat.uchicago.edu/~lekheng/courses/31060w14/GLRV.pdf)

## 独立执行和图

运行 `python -B experiment.py --out /tmp/bd335369-lit-r1/p01-rerun` 和 `python -B audit.py /tmp/bd335369-lit-r1/p01-rerun`，得到 780 行、零求解中断、两项附加判据为真、49,400 项 Gram 元素及 12 组有理数分解复验。另独立取八列 k=23 的 CGS，D=0.004501477579、B=6.63948e−17，最坏列对为 (7,8)。k=26 得 D=0.4999999999999999、B=4.00024829e−25，与正文有效位数一致。

用 Inkscape 将 `results/orthogonality.svg` 渲染至 PNG 后查看。左图红线进入约 0.5 的平台，右图同法的重构误差继续下降；图脚说明下界截断。两面板纵标范围不同；高度不能用来直接计算误差比。

## 可复验的边界

反转列序只检查本身高度对称的一组向量。实测同一行列尺寸和相同数学 Gram 的两个输入，k=25 时单遍 CGS 的 D 分别为 **0.06961947755725502 和 0.14285714285714307**，位于元素误差 0.1 的两侧。以下代码给原始矩阵补七个零行，再左乘元素为 ±1/4 的 16 阶正交 Walsh 矩阵。此例各输入元素可在 binary64 精确表示。CGS2 的 D 分别为 3.62e−16、4.44e−16。这里的 0.1 用于演示坐标依赖性，项目的主判据仍为 D>1e−3。

```sh
python - <<'PY2'
from experiment import run_cell
from qr_lab import lauchli
mu = 2**-25
a = [c + [0.0]*7 for c in lauchli(8, mu)]
b = [[(1 + (-1)**bin(i & (j+1)).count("1")*mu)/4 for i in range(16)] for j in range(8)]
for m in (a, b):
    print([run_cell(m, alg, "binary64")[0]["orth_max"] for alg in ("CGS","CGS2")])
PY2
```

建议把“首次越线”持续限定到给定坐标表示和离散扫描。该反例没有推翻原定比较，也没有证明一种算法在所有稠密输入上达到相同误差。
