# P01 · 编号尽头的抽样设计与精确覆盖

评审人 `/root/science_methods`，方法与原始证据职责。审查版本 `fca6fc4155f7fbb38dcb39435fe41eefe20ecea0`，目录 `serial-horizon--8fd9--p01`。Python 3.12.14，仅使用标准库。

**结论。** 对指定观察总体，三项假设的结果均可独立复算。两个估计器读取相同样本最大值。在缺号组，用同一组样本分别对末号与实际基数评分符合协议。合成的 100 张卡片中仅前 60 张可见时，实际卡片数仍是 100。分别以可见张数和实际张数解释这组数据会回答不同问题。

逐子集重建每个最大值分布，将经验累积分布直接与显著性水平比较，核对 8,178 个子集和 234 条覆盖记录。未借用程序的二分求界方法。重建九组模拟原始频数，核验全部 579 个直方图行的精确权重和每个连续整数边界。按权重独立核对 18 项组合的偏差、RMSE、覆盖和 Monte Carlo 标准误。模拟与精确覆盖的最大绝对差为 1.7174 个理论标准误。H3 的 k=8 前段组精确、模拟覆盖率均为零。

**M1 · 中优先级，负责人 P01。** 95% 的 78 个小总体设计中，38 个格点覆盖率为 100%，仅 1 个格点恰达 95%。覆盖率合格后，端点推断的实用性仍随样本量变化。对均匀总体 N=100，使用原始权重计算区间宽度的期望 Σways·(upper−m)/Σways，k=2、8、20 分别为 231.53、38.60、13.48 个编号。建议用这些同样本参数衡量进一步的区间或取样设计，列出精度与保守性之间的实际差异。V1 主要推断通过，此项为可测的深化方向。

## 可重复的审查命令

从所列版本检出项目，在项目根目录把下列 Python 代码交给 `python3 -B` 执行。脚本只读取项目证据。断言核对完整表格，输出报告用到的计数。

```python
import csv, math, random
from fractions import Fraction as F
from itertools import combinations
from collections import defaultdict, Counter
from pathlib import Path
D=Path("evidence")
rows=lambda n:list(csv.DictReader((D/(n+".csv")).open()))
M=math.comb
h=defaultdict(list)
for r in rows("maxima"): h[r["scenario"],int(r["k"])].append(r)
coverage=defaultdict(list)
subsets=0
for r in rows("audit"):
    n,k,level=int(r["n"]),int(r["k"]),F(r["confidence"])
    ms=[max(a) for a in combinations(range(1,n+1),k)]
    sums=Counter(ms)
    # Use the directly enumerated discrete CDF, independent of endpoint search.
    total=len(ms)
    hits=sum(v for m,v in sums.items() if F(sum(vv for mm,vv in sums.items() if mm<=m),total)>1-level)
    bias=F(sum(ms),total)-n
    assert (hits,total,F(hits,total),bias,(1+F(1,k))*(bias+n)-1-n)==(int(r['hits']),int(r['total']),F(r['coverage']),F(r['max_bias']),F(r['corrected_bias']))
    coverage[level].append(F(hits,total))
    if level==F(19,20): subsets+=total
max_z=0
for s in rows("summary"):
    scenario,k,target=s['scenario'],int(s['k']),int(s['value'])
    rr=h[scenario,k]
    pop={'uniform':range(1,101),'first_60_visible':range(1,61),'gap_41_80':[*range(1,41),*range(81,101)]}[scenario]
    rng=random.Random(int(rr[0]['seed'])); mc=Counter(max(rng.sample(pop,k)) for _ in range(2000))
    weights=[M(i,k-1) for i,m in enumerate(pop) if i>=k-1]
    for i,r in enumerate(rr):
        m,u=int(r['m']),int(r['upper'])
        assert int(r['ways'])==weights[i] and int(r['sampled'])==mc[m] and int(r['total_ways'])==M(len(pop),k)
        assert 20*M(m,k)>M(u,k) and 20*M(m,k)<=M(u+1,k)
    for mode,w in [('exact',weights),('mc',[int(r['sampled']) for r in rr])]:
        z=sum(w)
        hits=sum(wi for wi,r in zip(w,rr) if int(r['m'])<=target<=int(r['upper']))
        assert math.isclose(hits/z,float(s[mode+'_coverage']))
        for nm in ('m','corrected'):
            e=[(int(r['m']) if nm=='m' else (1+F(1,k))*int(r['m'])-1)-target for r in rr]
            for metric,val in [('bias',sum(wi*ei for wi,ei in zip(w,e))/z),('rmse',math.sqrt(sum(wi*ei**2 for wi,ei in zip(w,e))/z))]:
                assert math.isclose(val,float(s[f'{mode}_{nm}_{metric}']),abs_tol=1e-12)
    p=float(s['exact_coverage']); se=math.sqrt(p*(1-p)/2000)
    assert math.isclose(se,float(s['coverage_mc_se']))
    if se: max_z=max(max_z,abs(p-float(s['mc_coverage']))/se)
print("subsets",subsets,"coverage cells",sum(map(len,coverage.values())),"histogram",sum(map(len,h.values())),"summaries",len(rows('summary')))
for level,values in coverage.items(): print("level",level,"exactly nominal",values.count(level),"full coverage",values.count(1),"range",min(values),max(values))
print("worst coverage discrepancy in standard errors",round(max_z,4))
for k in (2,8,20):
    group=h['uniform',k]
    exact=sum(F((int(r['upper'])-int(r['m']))*int(r['ways']),int(r['total_ways'])) for r in group)
    print("k",k,"mean upper-minus-lower",round(float(exact),4))
```

签署 `/root/science_methods`。
