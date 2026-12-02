# P01 Clock Corridor — 方法与实现独立审查

批次 20261202-a83f6b，审查人为 method，审查对象为 391977fa5d3fedee7d2049ae9621a4c9a2eb8aee。使用 git archive 抽取发布树，运行 CPython 3.12.14，无外部服务。审查覆盖事前方案、clock_model.py、experiment.py、witness.py、两份测试及结果文件。

**结论：通过。** 对三种工况及所有预算的 3,072 条记录，我从种子重建隐变量，直接用两方向延迟计算可行区间和三个估计值。全部端点、估计、误差与宽度汇总，以及配对种子自助区间均一致。Q、32 探测的最近秩 p95 比为 0.478428351，95% 配对区间为 [0.388734353, 0.590838509]。两个基线接收同一段时间戳，最短时延取首个平局，不能读取真值或方向传播底值。工况间共享随机数，检验单位仍为 Q 内的 256 个种子。覆盖率和区间宽度按同一条轨迹解释。

**反向与不变量检查。** 所有服务端时间戳整体增加 10 的 80 次方，两个端点和所有点估计精确等量平移。将每次探测的服务端驻留时间增加 100 µs、同时顺延客户端收包时刻后，所有估计完全相同。原有负试验还覆盖跳变不相容、反向时序及最短 RTT 平局。运行 `python -B -m unittest -q`，7 项通过。不存在需移交的实现缺陷。该审核不验证真实网络、时钟漂移或其他排队分布。

下列审查参考程序可保存在项目外，进入指定提交的项目目录运行 `PYTHONPATH=. python -B /tmp/method_p01.py`。实测末行：

```text
3072 trials, 36 summaries, point 0.478428351, limits 0.388734353 0.590838509; 10**80 offset translation and increased residence passed
```

<details>
<summary>独立参考程序</summary>

```python
import csv, json, math, random
from fractions import Fraction
from pathlib import Path
from statistics import median, mean
from clock_model import estimate
p=Path('evidence'); trials=list(csv.DictReader((p/'trials.csv').open()))
summary=list(csv.DictReader((p/'summary.csv').open()))
params={'S':(2000,2000,4000,4000),'Q':(2000,2000,8000,2000),'F':(8000,2000,4000,4000)}
methods=['intersection','minimum_rtt','median_midpoint']
cells={}
for regime,(lf,lr,qf,qr) in params.items():
    for seed in range(1000,1256):
        rng=random.Random(seed); t=rng.randrange(-50000,50001)
        f=[];r=[]
        for i in range(128):
            f.append(lf+round(-math.log(1-rng.random())*qf))
            r.append(lr+round(-math.log(1-rng.random())*qr))
            n=i+1
            if n not in [1,8,32,128]: continue
            j=min(range(n),key=lambda j:f[j]+r[j])
            lo,hi=t-min(r),t+min(f)
            pts=[(hi+lo)/2,t+(f[j]-r[j])/2,t+median([(a-b)/2 for a,b in zip(f,r)])]
            cells[(regime,seed,n)]=(t,lo,hi,*pts)
assert len(trials)==len(cells)==3072
for row in trials:
    z=cells[(row['regime'], int(row['seed']),int(row['probes']))]
    assert z==tuple(float(row[k]) for k in ['truth','lower','upper',*methods])
    assert int(row['width'])==z[2]-z[1]
def rank(v,p): return sorted(v)[math.ceil(len(v)*p)-1]
for row in summary:
    k=methods.index(row['method'])
    vals=[v for (regime,seed,n),v in cells.items() if regime==row['regime'] and n==int(row['probes'])]
    signed=[v[3+k]-v[0] for v in vals]; absolute=list(map(abs,signed))
    assert [float(row[k]) for k in ('bias_us','median_abs_us','p95_abs_us','interval_coverage','median_interval_width_us')]==[mean(signed),median(absolute),rank(absolute,.95),mean(v[1]<=v[0]<=v[2] for v in vals),median(v[2]-v[1] for v in vals)]
primary=[v for (regime,seed,n),v in cells.items() if regime=='Q' and n==32]
def ratio(v):return rank([abs(x[3]-x[0]) for x in v],.95)/rank([abs(x[4]-x[0]) for x in v],.95)
r=random.Random(7801); boot=[ratio([primary[int(r.random()*256)] for _ in range(256)]) for _ in range(2000)]
point,lo,hi=ratio(primary),rank(boot,.025),rank(boot,.975)
expected=json.loads((p/'decision.json').read_text())['primary']
assert (point,lo,hi)==tuple(expected[k] for k in ['ratio','lower95','upper95'])
rows=[(0,-2,3,10),(20,21,29,35)]; a=estimate(rows)
k=10**80; b=estimate([(t1,t2+k,t3+k,t4) for t1,t2,t3,t4 in rows])
assert all(getattr(b,m)-getattr(a,m)==k for m in ['lower','upper',*methods])
assert estimate([(t1,t2,t3+100,t4+100) for t1,t2,t3,t4 in rows])==a
print(f'{len(trials)} trials, {len(summary)} summaries, point {point:.9f}, limits {lo:.9f} {hi:.9f}; 10**80 offset translation and increased residence passed')
```

</details>
