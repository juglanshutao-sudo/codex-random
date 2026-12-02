# P04 · 最终方法复验

批次 20261201-68f0cdf3。复验任务 /root/audit_method。最终冻结提交 `9d65659bb54d75fbe295266162dcbfe0b00fc4f6`，原 V1 提交 `fa7eeda8a085e7f0d13837c674fae29d6aa38921`。在最终冻结项目目录以 CPython 3.12.14 运行 `python -B -m unittest discover -v`，13 项通过。原独立审查脚本见 [V1 方法评审](method-v1.md)。

**M1 已关闭。** 对 linear、dtw 分别运行 ([1e200],[0.0])、([1e308],[-1e308])、([1e154]*3,[0.0]*3)，六次均按新契约抛出 ValueError 并报告最优平方代价超出有限浮点范围。用 [1e308,−1e308,1e308] 与自身对齐，对角路径代价为零；全带 DTW 的非对角极端单元可绕开。新测试同时核验了 CSV 入口的错误码与更正输入后的恢复。

**原实验。** 重新运行 V1 评审的独立全表 DP，对 218 个样本组合逐个重算 1,090 次对齐，主网格各项访问数、平方代价与 MAE 均相符。

**深化。** directions 从头重建三个按方向配对的归档文件，逐字节一致。用独立全表 DP 从方向原始 CSV 的 2,304 行观测恢复 240 次对齐；每个查询时刻的估计为相关参考索引的均值。全部匹配代价、MAE、访问量均与逐种子表相符，正负真值之和等于两倍查询序号。半径 8 下，轻漂移正向减负向的配对误差均值为 −0.0425156，正高 4 个种子、负高 8 个；重漂移为 −0.5136838，正高 3、负高 9。研究清楚区分了原先按种子奇偶分方向的主假设与后续同种子交叉实验。

```sh
out=$(mktemp -d)
python -B -m unittest -v test_review.CostRangeTests
python -B run.py directions --out "$out/directions"
diff -qr evidence/directions "$out/directions"
```

<details>
<summary>深化交叉核算脚本（在最终项目目录运行）</summary>

```python
import csv,gzip,statistics,math
from collections import defaultdict
from pathlib import Path
p=Path('evidence/directions')
def key(row):return int(row['drift']),float(row['noise']),int(row['seed'])
obs=defaultdict(list)
with gzip.open(p/'direction-sensors.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        d,z,s=key(row);j=int(row['j']);assert j==len(obs[d,z,s])
        assert abs(float(row['truth_pos'])+float(row['truth_neg'])-2*j)<1e-12
        obs[d,z,s].append(row)
scores=defaultdict(list)
for row in csv.DictReader((p/'direction-pairs.csv').open()):
    d,z,s=key(row);case=obs[d,z,s];method=row['method'];n=len(case);assert n==96
    radius=n-1 if method=='full' else 0 if method=='linear' else int(method[1:])
    maes=[]
    for sign in ('pos','neg'):
        X=[float(x['reference']) for x in case];Y=[float(x['query_'+sign]) for x in case]
        T=[float(x['truth_'+sign]) for x in case]
        D={(0,0):(0,None)}
        for i in range(1,n+1):
            for j in range(max(1,i-radius),min(n,i+radius)+1):
                adj=[(i-1,j-1),(i-1,j),(i,j-1)]
                prev=min((k for k in adj if k in D), key=lambda k:D[k][0])
                D[i,j]=D[prev][0]+(X[i-1]-Y[j-1])**2,prev
        cost=D[n,n][0]; pos=(n,n); matches=defaultdict(list)
        while pos!=(0,0):
            i,j=pos;matches[j-1].append(i-1);pos=D[pos][1]
        mae=statistics.fmean(abs(statistics.fmean(matches[j])-t) for j,t in enumerate(T))
        assert math.isclose(mae,float(row['mae_'+sign]),abs_tol=1e-12)
        assert math.isclose(cost,float(row['cost_'+sign]),abs_tol=1e-12)
        assert len(D)-1==int(row['cells_each'])
        maes.append(mae)
    diff=maes[0]-maes[1];assert math.isclose(diff,float(row['delta_pos_minus_neg']),abs_tol=1e-12)
    scores[d,method].append(diff)
for (d,m),v in scores.items():
    assert len(v)==12
    if m=='r8':print(d,m,statistics.fmean(v),sum(x>1e-12 for x in v),sum(x< -1e-12 for x in v))
print(len(obs),sum(len(v) for v in scores.values())*2)
```

</details>
