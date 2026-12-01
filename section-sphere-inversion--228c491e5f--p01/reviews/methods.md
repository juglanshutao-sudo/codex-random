# P01 方法与实现独立评审

2026-12-01 UTC，评审人 /root/methods。冻结提交 `2d263364d9d8180bbc0638b1cb31cc735fb6f2f2`。取证项目 `section-sphere-inversion--228c491e5f--p01`，协议 SHA-256 `af2c9af545781926ebdd259a75e0c3ede539dcdb7f23a9f18dfc5d2daf6af21e`。环境 CPython 3.12.14，独立计算用 SciPy 1.17.0。

## 裁决与方法

四个预注册点均支持样本 RMSE 比 ≤0.70 的有限条件主张。生成器按候选球尺寸决定命中率，条件抽样器使用独立随机流。截中大球的条件占比为 bp/[a(1−p)+bp]，其剖面超过 a 的概率为 √(1−(a/b)²)，所以每一重复的尾数服从 Bin(n,q)。两条路径每段有 200 个独立重复，同个重复的四种估计共享剖面。原始与限幅结果分列，推断仅按观测半径阈值计数。批次内 32 个生成器核验的最大 |z|=1.945，此数是描述性检查。偏差与 RMSE 口径分别核对，每组的配对比值 delta 法保留协方差，按单格 95% 正态近似报告，不将四格解释成联合区间。决策按冻结的点估计规则。

| 半径比、p，n 均为 800 | 已存样本 RMSE 比 | 精确二项期望风险 RMSE 比 |
| --- | ---: | ---: |
| 2、0.25 | 0.14828 | 0.15522 |
| 2、0.50 | 0.29021 | 0.28635 |
| 3、0.25 | 0.06857 | 0.06332 |
| 3、0.50 | 0.10403 | 0.10971 |

## 反例、影响与验收

近重合压力设置下 a=1，b=1.000001，p=0.5，n=200。对全部 201 个可能尾数精确加权后，零尾数概率为 0.868080。推断输出的名义 Wilson 95% 区间实际覆盖真 p 的概率只有 0.868080，输出空集合的概率为 0.009068。双校正相对朴素的真实 RMSE 比为 1.001409。有限样本与几何不可辨识性在应用者读取 `dual_wilson95` 时都重要。影响为边界不确定性解释，四个登记单元的结论保持成立。验收应给出近重合时零尾数和区间覆盖、空交集的明确语义，并把主条件与压力结果分开。可通过枚举核对精确置信集合或披露近似覆盖的偏差。

## 已执行命令及证据

在冻结项目目录设置 `PYTHONDONTWRITEBYTECODE=1`。运行 `python3 -B -m unittest -v` 获 7 项通过。`python3 -B spheres.py study --out /tmp/methods-228c491e5f/p01` 产生 6400 行重复与 800 行压力数据。`diff -qr evidence/study /tmp/methods-228c491e5f/p01` 返回 0。全部种子编号及 6400 行逐重复估值由下列审计重算。正式实验的逐剖面数据可按种子重生，库中样例保留逐剖面 CSV。


## 独立计算的实际命令

在冻结项目目录执行以下命令即可复核独立运算。

```sh
python3 -B - <<'PY'
import csv, math, statistics, sys
from collections import defaultdict
from pathlib import Path
from scipy.stats import binom
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from spheres import interval

base = Path('evidence/study')
by_cell = defaultdict(list)
for row in csv.DictReader((base / 'repetitions.csv').open()):
    n, k, j = (int(row[key]) for key in ('n', 'tail_count', 'rep'))
    r, p = (float(row[key]) for key in ('ratio', 'fraction'))
    off = 1_000_000 if row['path']=='conditional' else 0
    assert int(row['seed']) == 100000 + 1000*int(row['group']) + off + j
    q, t = k/n, math.sqrt(1-1/r**2)
    h = lambda w: w / (r*(1-w)+w)
    want = [q, q/t, min(q/t,1), h(q), h(q/t), h(min(q/t,1))]
    for key, expected in zip(('naive','geometry_raw','geometry','size','dual_raw','dual'),want):
        assert math.isclose(float(row[key]),expected,rel_tol=2e-14,abs_tol=2e-14)
    by_cell[r,p,n,row['path']].append(want)
print('paired cells, replicates', len(by_cell), set(map(len,by_cell.values())))

for (r,p,n) in [(2,.25,800),(2,.5,800),(3,.25,800),(3,.5,800),(1.000001,.5,200)]:
    ks = np.arange(n+1)
    qhat = ks/n
    t = math.sqrt((r-1)*(r+1))/r
    q = t*r*p/(1-p+r*p)
    w = np.minimum(1,qhat/t)
    dual = w/(r*(1-w)+w)
    weights = binom.pmf(ks,n,q)
    assert abs(weights.sum()-1)<2e-14
    ratio = math.sqrt(np.dot(weights,(dual-p)**2)/np.dot(weights,(qhat-p)**2))
    ci = [interval(int(k),n,1,r) for k in ks]
    coverage = sum(pi for pi,i in zip(weights,ci) if i and i[0]<=p<=i[1])
    empty = sum(pi for pi,i in zip(weights,ci) if i is None)
    print(r,p,n, 'exact RMSE ratio, coverage, empty, P0',ratio,coverage,empty,weights[0])
PY
```
