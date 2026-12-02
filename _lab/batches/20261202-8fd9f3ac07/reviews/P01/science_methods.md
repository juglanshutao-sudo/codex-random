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

## V3 最终方法复核

**通过，M1 已关闭。** 审查版本 `1b535c3cce1b91119666fa4dc8eab2619119b0ce`。在该提交的独立归档中重跑前述 V1 脚本及 `python3 -B -m unittest -q`，16 项测试通过。V3 保留了原协议的固定样本量结果，并补报区间跨度。三个固定样本量的平均跨度 231.53、38.60、13.48 与 V1 复核完全一致。

执行 `python3 -B gap_sweep.py /tmp/gap.csv` 和 `python3 -B serial.py sequential-study --out /tmp/seq`，60 个缺口设计、24 个查看位置与方法的组合、760 行停抽轨迹，三份 CSV 与归档逐字节一致。另用下面的容斥计算独立检查全程覆盖，避免复用开发者的动态规划。每个查看点发生漏盖，等价于该时点之前的所有标签都在一个低号范围内；不同查看点的这些范围嵌套，因此可直接计数其交集。24 个全程覆盖分子与单次覆盖、平均跨度全部一致。N=20 时普通与分摊预算程序停抽的覆盖条数分别为 264/380 与 332/380。N=100 十次查看的全程覆盖率由 78.88% 增至 97.56%，最后一次平均跨度由 29.92 增至 60.38。范围限定为均匀无放回抽样、已定最大查看次数；观察过程与假设相符。

下面是独立复核代码，从本项目目录以 `python3 -B` 运行。

~~~python
import csv,itertools,math
from fractions import Fraction as F
from functools import lru_cache
C=math.comb; P=math.perm
rows=lambda f:list(csv.DictReader(open("evidence/"+f+".csv")))
@lru_cache(None)
def upper(m,k,alpha):
    u=m
    while F(C(m,k),C(u+1,k))>alpha: u+=1
    return u
for r in rows("gap-placement"):
    a=int(r["first_missing"]); frame=[i for i in range(1,101) if not a<=i<a+40]; k=8
    probs=[F(C(j,k-1),C(60,k)) for j in range(k-1,60)]
    m=frame[k-1:]; u=[upper(i,k,F(1,20)) for i in m]
    err=[i-100 for i in m]; corrected=[F(9*i,8)-101 for i in m]
    stats=[sum(p*x for p,x in zip(probs,stat)) for stat in [err,[x*x for x in err],corrected,[x*x for x in corrected],[q>=100 for q in u],[q-x for q,x in zip(u,m)]]]
    assert stats==[F(r[f]) for f in ("max_bias","max_mse","corrected_bias","corrected_mse","coverage","mean_width")]
for r in rows("sequential"):
    n,k,alpha=int(r["n"]),int(r["look"]),F(r["local_alpha"])
    cut=[max((m for m in range(j,n+1) if F(C(m,j),C(n,j))<=alpha),default=j-1) for j in range(1,k+1)]
    total=P(n,k); joint=0
    # Inclusion-exclusion across sets "first j labels all fall within its cutoff".
    for m in range(k+1):
        for lks in itertools.combinations(range(1,k+1),m):
            v=1; prev=0
            for j in lks:
                space=cut[j-1]-prev
                v*=P(space,j-prev) if space>=j-prev else 0
                prev=j
            joint+=(-1)**m*v*P(n-prev,k-prev)
    assert joint==int(r["all_look_hits"]) and F(joint,total)==F(r["joint_coverage"])
    assert total-P(cut[-1],k)==int(r["look_hits"])
    width=sum(F(C(m-1,k-1),C(n,k))*(upper(m,k,alpha)-m) for m in range(k,n+1))
    assert width==F(r["mean_width"])
for r in rows("stopping"):
    a,b=int(r["first"]),int(r["second"]); alpha=F(1,5) if r["method"]=="per_look" else F(1,10)
    u,v=upper(a,1,alpha),upper(max(a,b),2,alpha); fixed=(u>=20,v>=20)
    assert [u,v,int(fixed[0]),int(fixed[1]),int(fixed[0] if a<=4 else fixed[1]),int(all(fixed))]==[int(r[f]) for f in ("upper_first","upper_second","hit_first","hit_second","hit_stopped","hit_both")]
print("60 gap frameworks; 24 inclusion-exclusion joint coverages and widths; 760 stopping paths passed")
~~~

最终签署 `/root/science_methods`，2026-12-02 UTC。
