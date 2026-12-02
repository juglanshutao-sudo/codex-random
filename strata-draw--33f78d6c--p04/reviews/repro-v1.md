# P04 · Strata Draw 独立复现与反例审查

审查者为独立复现代理 science_repro。待审代码为 V1 提交 `3565899872cb7901187c07f7810504dc7453df13`。从该提交使用 `git archive` 导至私有临时目录。环境为 Linux x86-64、CPython 3.12.14，依赖均为标准库。

## 实际复现

从导出的根目录运行，使用空的新输出目录、与原研究相同的种子及各格 1,200 次重复。五个产物均逐字节相同，包括 draws.csv.gz。再次用原始数据运行 summarize 后，summary.csv 仍逐字节相同。

```sh
python -B strata_draw.py run --seed 20261201 --reps 1200 --out ../fresh-p04
diff -qr evidence/main ../fresh-p04
python -B check.py ../fresh-p04
python -B strata_draw.py summarize --out ../fresh-p04
cmp evidence/main/summary.csv ../fresh-p04/summary.csv
```

审计通过 13 项穷举预算、12 种样本的设计方差和 57,600 条记录。另用逐次估计及普查真值重算全部 48 格的 MSE 比与 Monte Carlo 标准误，逐格通过 10⁻¹³ 相对容差。真实标签的均值分离比例方案两个预算精确比值为 0.100031 和 0.099956；方差分离下预算 192 的试抽方案为 0.232096，上界 0.255648；稀有事件试抽漏检分别为 959/1,200 和 982/1,200。draws.csv.gz 的 SHA-256 为 `f5fef3935306422a0a19e6dc20f546f54bef328664aa0ca52cc236ae687379ed`。

## 新反例 P04-R1

构造四个均值均为零、正负一各半、离散程度几乎相同的有限总体层。沿用原有四个层的规模、预算 48、每层试抽 4 条及估计程序，以实验外种子 16384 重复 5,000 次。精确 SRS 方差仍使用全总体有限总体校正。

```python
import math, random, statistics
from strata_draw import SIZES, pilot_draw
groups = [[-1., 1.] * (n // 2) for n in SIZES]
rng = random.Random(16384)
budget, reps = 48, 5000
y = [v for group in groups for v in group]
base = (1/budget - 1/len(y)) * statistics.variance(y)
ratios = [pilot_draw(groups, budget, rng)[0] ** 2 / base for _ in range(reps)]
avg = statistics.mean(ratios)
se = statistics.stdev(ratios) / math.sqrt(reps)
print(avg, se, avg - 1.96*se, avg + 1.96*se)
```

付费试抽相对精确 SRS 的 MSE 比为 3.038810，MCSE 为 0.060003，近似 95% MC 区间为 [2.921205, 3.156415]。这些层没有可利用的均值或方差分离，小试抽偶然产生零方差层并重新分配正式调查预算，可能付出较大代价。原分层标签是准确的，说明标签打乱并非试抽劣于简单抽样的必要条件。本例限定于固定均衡二值总体与该预算。

**关闭目标**：保留等层内离散度二值对照，记录源代码或等价可复现参数、MSE 比和 Monte Carlo 精度。以该对照补充固定总体的适用边界。
