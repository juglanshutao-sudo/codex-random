# P02 独立复现终验

评审 /root/review_replica，批次 20261202-48b7b984，最终 SHA `ccacc671f5731359336af8be32df3bf8213440b1`。

**结论：原网格、邻域损失反例及 150 株 Iris 的实测改进均通过。** 原专项 18 张独立矩阵、解析谱与 640 行网格重放通过。以打包的四项原始测量和 SciPy 重新构建距离，独立作双中心化，数值上逐项复得 8 行汇总。二维欧氏距离两法均保持 54 个原始近邻集合。二维 Bray–Curtis 两法均保持 37 个，但原尺度应力分别为 0.055581 和 0.060234。修正全维对目标应力为 3.74×10⁻¹⁶，对原始距离为 1.273644，全部 150 个近邻集合恢复。

首个损失样例的直接法保持 8 个、修正法保持 7 个。反排标签并放大三倍后原尺度应力分别仍为 0.123994 和 0.110474，两个保持数也相同。此例表明应力下降可与丢失一个完整近邻同时发生。测量限定于这四个尺寸及此相异度定义，额外测量维度、变量换单位或精度权重都会改变近邻。

## 重放命令

在最终快照内先运行 V1 的独立评审脚本，再运行下列终验代码。两次命令退出码均为 0，终验脚本的输出附在文末。

```sh
cd /tmp/48b7-snapshots/ccacc671f5731359336af8be32df3bf8213440b1/ordination-shift--48b7b984--p02
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B /workspace/lab-obs/ordination-shift--48b7b984--p02/reviews/replica-check.py "$PWD"
report=/workspace/lab-obs/ordination-shift--48b7b984--p02/reviews/replica-final.md
awk '/^```python$/{p=1;next} p && /^```$/{exit} p' "$report" | OPENBLAS_NUM_THREADS=1 python -B -
```

```python
import csv, numpy as np
from scipy.spatial.distance import pdist, squareform
def nn(M):
    a=M.copy();np.fill_diagonal(a,np.inf)
    return (a<=a.min(axis=1)[:,None]+1e-10*M.max())
def axes(D):
    n=len(D);j=np.eye(n)-np.ones((n,n))/n
    e,v=np.linalg.eigh(-.5*(j@(D**2)@j))
    return e[::-1],v[:,::-1]
def measures(D):
    n=len(D);e,v=axes(D);c=-e[-1] if e[-1]<-1e-10*np.max(abs(e)) else 0.
    T=np.sqrt(D**2+2*c*(1-np.eye(n)))
    out=[]
    for k in [2,n-1]:
        for target in [D,T]:
            e,v=axes(target); use=min(k,sum(e>1e-10*max(abs(e))))
            fit=squareform(pdist(v[:,:use]*np.sqrt(e[:use])))
            out.append((use,sum((nn(D)==nn(fit)).all(axis=1)),np.linalg.norm(fit-D)/np.linalg.norm(D),np.linalg.norm(fit-T)/np.linalg.norm(T)))
    return c,out
r=list(csv.reader(open('data/iris-measurements.csv')))[1:]
x=np.array([[int(round(float(v)*10)) for v in row[:4]] for row in r])
saved=list(csv.DictReader(open('demo/field/iris-summary.csv')))
for metric,D in [('euclidean',squareform(pdist(x/10))),('bray_curtis',squareform(pdist(x,metric='braycurtis')))]:
    c,rec=measures(D)
    rows=[row for row in saved if row['distance']==metric]
    for (used,preserved,raw,corr),row in zip(rec,rows):
        assert used==int(row['used_axes']) and preserved==int(row['raw_to_map'])
        assert abs(raw-float(row['map_stress_raw']))<1e-10 and abs(corr-float(row['map_stress_corrected']))<1e-10
    print(metric,len(x),c,rec)
def read(f):
    values=list(csv.reader(open('demo/field/'+f)))
    return np.array([list(map(float,r[1:])) for r in values[1:]])
d=read('loss.csv');rev=read('loss-reversed-triple.csv')
np.testing.assert_allclose(d[::-1,::-1]*3,rev)
for t in (d,rev):
    print('generated loss',[(x[1],round(x[2],10)) for x in measures(t)[1][:2]])
```

## 原始输出

```text
euclidean 150 0.0 [(2, np.int64(54), np.float64(0.041796448535193986), np.float64(0.041796448535193986)), (2, np.int64(54), np.float64(0.041796448535193986), np.float64(0.041796448535193986)), (np.int64(4), np.int64(150), np.float64(4.808946461263518e-16), np.float64(4.808946461263518e-16)), (np.int64(4), np.int64(150), np.float64(4.808946461263518e-16), np.float64(4.808946461263518e-16))]
bray_curtis 150 0.05937494021105575 [(2, np.int64(37), np.float64(0.0555813760144008), np.float64(0.6200830380320032)), (2, np.int64(37), np.float64(0.06023427349092435), np.float64(0.6097695741659117)), (np.int64(56), np.int64(75), np.float64(0.10184324066557407), np.float64(0.5686412846565121)), (np.int64(148), np.int64(150), np.float64(1.2736441171558537), np.float64(3.7407644415216627e-16))]
generated loss [(np.int64(8), np.float64(0.1239938652)), (np.int64(7), np.float64(0.1104743083))]
generated loss [(np.int64(8), np.float64(0.1239938652)), (np.int64(7), np.float64(0.1104743083))]
```
