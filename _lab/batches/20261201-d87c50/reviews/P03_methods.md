# P03 Arc Calipers 方法与实现复核

独立方法与实现审查者 `/root/designscan`，被审查的 V1 提交为 `a41e7f3f312614de594fba005d7d682b4056be97`。所有命令针对这个提交的独立 `git archive` 副本运行。环境为 Linux x86_64、CPython 3.12.14。

已读 `PROTOCOL.md`、`circles.py`、`experiment.py`、`test_circles.py` 及 `evidence/` 下全体拟合、分组汇总、尾部点云、决定和配对平移结果。运行 `python -B -m unittest -q` 通过全部 5 项。NumPy 2.3.5、SciPy 1.17.0。独立从 5,760 行拟合结果恢复 60 组最近秩中位绝对误差、95% 分位与有符号中位数。每组 96 个不同重复，所有表值一致。

额外基线采用点云中心化数据的最小奇异值除以 √n，得到最优正交直线的 RMS。原始最极端有限拟合的圆 RMS 为 0.042771028372982633，直线 RMS 为 0.0427710070025238。圆半径 126712.4803824598，Jacobian 条件数 2.6530e12。反转点序、旋转 90° 结果在此个案复现到约十位有效数字。直线极限的 RMS 在该云上更低，有助于理解巨大的有限半径；此证据无法证明圆目标没有更优有限解。

**要求修复：有效点云被判共线。** 一个 300 点半径 1e306 的匀角正圆在可表示范围内，两个方法却报告 `degenerate`，伴随 NumPy 均值归约溢出。相同的单位半径输入均返回 1.0。先用安全的共同尺度再居中，或准确报告超出数值范围，可避免将量纲问题误归因为几何退化。复查半径 1 与 1e306 的正圆（目标相对误差 1e−10）、真正的直线以及原登记结果。

```python
import numpy as np
from circles import fit_circles
a = np.linspace(0, 2*np.pi, 300, endpoint=False)
p = np.column_stack([np.cos(a), np.sin(a)])
for scale in (1., 1e306):
    print(scale, fit_circles(scale*p))
```

## 可重跑的独立核对

在项目目录以 `python -B` 执行下列代码。

```python
from csv import DictReader
from gzip import open as gzopen
import math, statistics
import numpy as np
from circles import fit_circles
from scipy.linalg import svd
rows=list(DictReader(gzopen('evidence/fits.csv.gz','rt')))
qq=lambda a,k: sorted(a)[math.ceil(k*len(a))-1]
n=0
for s in DictReader(open('evidence/summary.csv')):
 group=[r for r in rows if all(r[k]==s[k] for k in ('span','sigma','frame','method'))]
 vals=[float(r['signed_error']) if r['status']=='ok' else math.inf for r in group]
 assert len(group)==96 and len(set(r['rep'] for r in group))==96
 assert statistics.median(vals)==float(s['median_signed'])
 for m,k in [('median_abs',.5),('p95_abs',.95)]:
  assert qq([abs(v) for v in vals],k)==float(s[m])
 n+=1
print("raw fits",len(rows),"summary groups verified",n)
p=np.loadtxt('evidence/worst_finite_points.csv', delimiter=',',skiprows=1)
centered=p-p.mean(axis=0); _,sv,_=svd(centered,full_matrices=False)
print("orthogonal best line RMS",sv[-1]/math.sqrt(len(p)))
for label,q in [('original',p),('reversed',p[::-1]),('rotated90',np.column_stack((-p[:,1],p[:,0])))]:
 f=fit_circles(q)[1]
 print(label,f.radius,f.rms,f.jac_condition)
```
