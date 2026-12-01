# P01 Ratio Compass 方法与实现复核

独立方法与实现审查者 `/root/designscan`，被审查的 V1 提交为 `a41e7f3f312614de594fba005d7d682b4056be97`。所有命令针对这个提交的独立 `git archive` 副本运行。环境为 Linux x86_64、CPython 3.12.14。

已读 `PROTOCOL.md`、`ratio.py`、`study.py`、`compass.py`、`verify.py`、`test_ratio.py`、`results/raw.npz` 及表格。NumPy 2.3.5。项目目录运行 `python -B -m unittest -q`（6 项）和 `python -B verify.py` 均通过。

独立计算以 `abs((r*x-y)*x) <= z*hypot(y-c*x, sqrt(1-c*c)*x)` 判定 delta 覆盖。该写法避免直接计算观测比值。Fieller 使用原始对比检验。两种方法与所有 221,184 个单元/抽样记录均一致，配对 Monte Carlo 标准误的最大差为 0。另在相关系数 0.999999999999 和 9,999 个不属于登记网格的三元组上未见 Fieller 成员误判。共享抽样符合配对设计；27 个网格条件的误差相关。固定网格支持登记结论。

**要求修复：极小正置信度。** 下面的合法输入返回退出码 2，错误信息指向本例有效的尺度和标准误。计算 `(1-confidence)/2` 会舍入为 0.5，产生 z=0。重查时要求用户得到所选小正置信度的有界集合，或在 CLI 中预先明示可支持的精度范围及与置信度相关的错误。常规置信度与 27 个登记单元应保持可复现。

```sh
python -B compass.py case --x 2 --y 1 --confidence 1e-18
```

## 可重跑的独立核对

在项目目录以 `python -B` 执行下列代码。

```python
from csv import DictReader
from statistics import NormalDist
import math
import numpy as np
from ratio import fieller
z=NormalDist().inv_cdf(.975)
with np.load('results/raw.npz') as archive:
 u,v=archive['draws'].T
 codes=archive['outcomes']
 rows=list(DictReader(open('results/summary.csv')))
count=0; maxse=0
for cell,s in zip(codes,rows):
 d,r,c=map(float,(s['d'],s['ratio'],s['corr']))
 x=d+u; y=r*d+c*u+np.sqrt(1-c*c)*v
 f=np.abs(y-r*x) <= z*np.sqrt(1-2*c*r+r*r)
 # Different algebra: delta condition expressed without dividing by x.
 h=np.abs((r*x-y)*x)<=z*np.hypot(y-c*x,np.sqrt(1-c*c)*x)
 assert np.array_equal(f,cell&8!=0) and np.array_equal(h,cell&16!=0)
 paired=f.astype(float)-h
 maxse=max(maxse,abs(paired.std(ddof=1)/np.sqrt(len(u))-float(s['paired_mcse'])))
 count+=len(f)
print("registered flags",count, "max paired MCSE difference",maxse)
rng=np.random.default_rng(404)
c=.999999999999; X=rng.normal(size=9999); Y=rng.normal(size=9999); ratio=rng.normal(size=9999)
res=fieller(X,Y,corr=c,z=1.)
direct=(Y-ratio*X)**2 <= (ratio-c)**2 + (1-c)*(1+c)
print("high-correlation disagreements",sum(res.contains(ratio)!=direct))
```
