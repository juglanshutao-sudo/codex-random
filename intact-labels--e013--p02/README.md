# 整簇换签

如果一所学校的两名学生总是一起分到同一试验臂，把他们的签拆开会让多少无效处理看起来有效？本实验用 8 个双人簇复现整簇随机分派。每次试验都已知处理没有作用，观察到的误报率因此可以直接用来比较两种分析。

**复算现成结果**（项目根目录，Python 3.12 已安装 NumPy 时）：

```sh
OPENBLAS_NUM_THREADS=1 python -B verify.py
```

**干净启动**（需能安装依赖）：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B v0.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python -B experiment.py --out replay
.venv/bin/python -B verify.py replay
OPENBLAS_NUM_THREADS=1 .venv/bin/python -B -m unittest -v
XDG_CACHE_HOME="$PWD/.mplcache" MPLCONFIGDIR="$PWD/.mplcache" .venv/bin/python -B figure.py replay
```

示范图在 [evidence/v1/false-positives.png](evidence/v1/false-positives.png)。完整默认运行每个相关水平 5000 次，也可用 `python -B experiment.py --rho 0 .2 1 --reps 300 --seed 41 --out replay` 检查其他条件。不同种子、重复数或相关水平的结果归入指定目录。这里使用 1 个 BLAS 线程以便在小矩阵上复算。

## 结果

下面每层的分母为 5000。每次都重新生成结局、再随机抽一个簇签。ρ=0 时的个体法基线需要在这种独立同分布的结局模型上求平均。若把给定 16 人的结局和簇归属固定，两法的条件误报率分母都是 70。前两个零相关连续数组的个体法分别拒 0/70、8/70，整簇法均拒 2/70。[固定结局实例与离散敏感性](V3.md)

主比较令两个检验在零相关、无额外并列时的理论误报率接近 2.86%。单元格是模拟误报率及 95% Wilson 区间；差列是同次试验中个体法减整簇法的百分点数及其配对 95% 区间。

| 阈值 | 簇内相关 | 整簇误报率（%） | 个体误报率（%） | 差（百分点） |
| --- | ---: | ---: | ---: | ---: |
| 2/70 | 0 | 2.64 [2.23, 3.12] | 2.72 [2.30, 3.21] | 0.08 [−0.40, 0.56] |
| 2/70 | 0.3 | 2.78 [2.36, 3.27] | 5.22 [4.64, 5.87] | 2.44 [1.88, 3.00] |
| 2/70 | 0.7 | 3.04 [2.60, 3.55] | 11.02 [10.18, 11.92] | 7.98 [7.21, 8.75] |
| 0.05 | 0 | 2.64 [2.23, 3.12] | 4.86 [4.30, 5.49] | 2.22 [1.64, 2.80] |
| 0.05 | 0.3 | 2.78 [2.36, 3.27] | 8.36 [7.62, 9.16] | 5.58 [4.89, 6.27] |
| 0.05 | 0.7 | 3.04 [2.60, 3.55] | 14.76 [13.80, 15.77] | 11.72 [10.83, 12.61] |

在相关为 0.7 的 5000 次试验里，主阈值下有 407 次仅个体法拒绝，8 次仅整簇法拒绝，净多 399 次误报。正相关让同簇的两人往往一起偏高或偏低。把两人分开的虚拟抽签会低估整簇分派产生大均值差的机会。

两侧绝对均值差在互补分派上相同。70 个簇签的最小双侧 p 值为 2/70，下一个为 4/70，已超过 0.05。惯用 5% 阈值下，即使个体独立，两法也会出现差距。把阈值同时调至 2/70 后，独立个体法的理论误报率为 366/12870，整簇法为 2/70；这个对照将相关性带来的变化与粒度差区分开。预案中的四类判据均达到。区间量化 5000 次模拟的误差，每次试验的置换分布已完整枚举。

### 从一个结果追到原始数据

按保存顺序，相关 0.7 时首个“仅个体法在主阈值拒绝”的例子是重复 21（从 0 计数，按分歧事后选作说明）。簇 1、3、6、7 接受处理，观察均值差 −0.74557。真实分派空间中 8/70 个签同样或更极端；拆开个人后只有 308/12870 个签达到该差异。相应 p 值为 0.1143 和 0.0239。

```sh
python - <<'PY'
import csv
import numpy as np

with open("evidence/v1/trials.csv") as handle:
    print(next(r for r in csv.DictReader(handle) if r["rho"] == "0.7" and r["rep"] == "21"))
with np.load("evidence/v1/outcomes.npz") as data:
    print(data["y"][list(data["rhos"]).index(0.7), 21])
PY
```

## 承诺、实现与核验

[事前预案](PROTOCOL.md)规定尖锐零效应、自变量、数据生成、阈值、失败门槛、区间与适用范围。此项目面向需要检查置换单位的实验设计者，给定结局和实际分派完全相同的两种精确分析。主要难点有两项：小簇数下两种 p 值的粒度相差很大；同一重复中的两次拒绝判定相关。对照阈值处理前者，逐次配对区间处理后者。

- **V0** 先用 [v0.py](v0.py) 对 0 至 15 的固定结局逐签枚举。两法均恰有两签最极端，分母分别为 70 与 12870。常数结局时所有签同样极端，一人一簇时两种抽签空间重合。原始 70 行与已知答案在 [evidence/v0](evidence/v0/)。这一步确认统计量和比较方向，相关数据中的误报率留到 V1 检验。
- **V1** 用 [experiment.py](experiment.py) 对每个真实分派同时计算所有 70 个簇签与 12870 个人签，获得 15000 行试验。原始 [trials.csv](evidence/v1/trials.csv) 保存相关、重复、处理簇组合编号、观测均值差和两种极端计数。组合编号取 `itertools.combinations(range(8),4)` 的字典序位置。双侧 p 值分别等于两个尾部计数除以各自总签数。[outcomes.npz](evidence/v1/outcomes.npz) 保留 float64 个体结局，轴顺序为相关水平、重复、簇、人；`rhos` 给出第一轴顺序。
- **验证** [verify.py](verify.py) 从保存文件核验全部行及报表计数、逐法区间、配对差区间，另用纯 Python 按定义计算每层首尾共六次试验的完整双尾计数。[audit.json](evidence/v1/audit.json) 给出复算值。[四项测试](test_experiment.py) 涵盖固定与常数数据、一人簇的全部 70 个观察分派、两个阈值的取整边界及完全相关时的种子复现。[figure.py](figure.py) 从 [summary.json](evidence/v1/summary.json) 生成左右两种阈值的图；目视复查覆盖全部误差线。
- **结论范围** 这里评估每簇两人、均衡分派、簇间独立、同方差正态随机截距下的误报。零相关时对个体法的解释依赖于独立同分布的结局模型。大小不等的簇、配对分派、缺失、处理异质性和检验功效需要各自的试验。逐层区间未校正同时覆盖率。

## 查阅与差距

2026-12-03 通过网页访问核对下列原始研究和官方资料。全部样本和脚本为本项目生成。项目源码、样例与文档见 [MIT 许可](LICENSE)。外部资料仅作引用，保留各自版权。NumPy 为 BSD-3-Clause，Matplotlib 使用其 PSF 衍生许可，仅用于作图。本地复现环境为 CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。

| 实际打开的位置 | 对照的能力 | 本项目的取舍与差距 |
| --- | --- | --- |
| Wang 与 De Gruttola（2017），PubMed 摘要和图 1 图注。[论文](https://pubmed.ncbi.nlm.nih.gov/28464567/) | 讨论平行与阶梯楔形整簇试验的置换检验，模拟多种条件下的误报与功效 | 本项目单独控制置换单位与阈值粒度；未实现匹配加权、生存结局和阶梯楔形设计。 |
| Cochrane Handbook，第 23 章 23.1.4 与 23.1.4.1。[方法与课堂实例](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-23) | 用课堂试验解释设计效应 1+(M−1)ICC 及有效样本量 | 此处连续结局可追到每一种分派；未检验该指南的荟萃分析近似校正。 |
| SciPy 官方 permutation_test，Parameters 与 Notes 的 unpaired statistics 小节。[API 文档](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html) | 区分独立与配对交换方式，达到全部组合数时枚举，并解释双侧定义与随机近似 | 本项目用平衡设计下绝对均值差的完整尾部，显式保留重复对照和簇标签；没有实现通用配对 API 或随机置换近似。 |

## 审查修订

[V2 单位缩放复现报告](V2.md)记录了两种枚举实现的修复、三种量纲的并列样例，以及重新运行所有预案试验后的逐项核对。冻结 V1 的原始文件仍可按原路径核验。

[V3 固定分派研究](V3.md)提供逐签查询、连续与离散结局的分布及 31500 行独立整数反算结果。[条件分派图](evidence/v3/conditional-counts.png)比较同一批样本在三种记录精度下的拒签数。运行 `python -B audit_conditional.py` 可直接核验保存的 V3 产物。
