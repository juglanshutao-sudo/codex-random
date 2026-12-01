# P02 Pattern Berth — 方法与实现独立审查

批次 20261202-a83f6b，审查人为 method，审查对象为 d6b7633d18b0b68634bf1e9a75519df920499e70。使用 git archive 抽取发布树，CPython 3.12.14。审查覆盖 PREREGISTRATION、README、packing.py、study.py、berth.py、测试和逐种子证据。

**实验数字通过，V1 内置审核器需修复。** 针对 256 条到货流，另行逐箱扫描，找到每一步的真实 Best Fit、预留配对合法箱以及最早箱号，同原实现逐帧比较。两法合计 262,144 个放置决定、每步的余量和箱数全部相同。128 对顺序共享直方图。历史随机流与到货随机流分开，策略只接收历史与当前物品。32 个配对种子的 5,000 次重采样按种子 8417 重建，8 个格子的均值和双侧区间均在 10⁻¹² 以内重合。H1 的 95% 区间为 [22.03, 23.38] 箱/百件，H2 为 [−36.29, −34.08]。原有 6 项单元测试通过。

**M1，可复现的假通过。** 给审计函数四个相同小件，在每个小件都可合箱时故意让 Best Fit 每次开新箱。合法 Best Fit 需 2 箱，伪造证书报 4 箱，`audit` 仍返回 2（离线最优），未报告伪造。另用历史 [4,4,6]、到货 [4,4,4,4]，合法的预留箱号是 [1,2,1,3]；将第二件放进第一箱后给出正确载量和箱数，让伪造箱号变成 [1,1,2,3]，同样通过。后者连终态公式也满足。假通过会削弱对将来算法回归的防护，当前提交的全部真实数据已由本次外部算法逐帧核实。建议 P02 负责人在独立审核路径中逐步验证 Best Fit 的最佳余量和先后决胜、预留分流规则与箱号，并将上述两条作为回归检查。请用冻结修订版重跑，在此报告补记结果。生产物流、其他尺寸和历史机制均超出本实验。

将下面的独立参考程序保存为 /tmp/method_p02.py，在项目目录运行 `PYTHONPATH=. python -B /tmp/method_p02.py` 与 `python -B -m unittest -q`。实测输出：

```text
full-frame policy comparisons 262144 all equal; histogram pairs 128 bootstrap cells 8
false-valid Best Fit trace: 2→4 audit returned 2
Ran 6 tests ... OK
```

<details>
<summary>独立参考程序</summary>

```python
import csv, hashlib, random
from math import ceil
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean, quantiles
from study import scenario
from packing import replay, audit
base=Path('evidence/v1')
rows=list(csv.DictReader((base/'raw.csv').open())); summaries=list(csv.DictReader((base/'summary.csv').open()))
assert len(rows)==256==len({(row['seed'],row['p_large'],row['order']) for row in rows})
history_by_seed={}; histograms={}; count=0
for row in rows:
    seed,mix,order=int(row['seed']),row['p_large'],row['order']
    history,arrivals=scenario(seed,mix,order); key=(seed,mix)
    assert history_by_seed.setdefault(seed,history)==history and histograms.setdefault(key,Counter(arrivals))==Counter(arrivals)
    assert hashlib.sha256(bytes(arrivals)).hexdigest()==row['order_sha256']
    ratio=min(Fraction(1), Fraction(history.count(6),history.count(4))) if 4 in history else Fraction(1)
    best=[]; res=[]; pool=[]; nsmall=0
    for a,f in zip(arrivals,replay(history,arrivals),strict=True):
        nsmall+=a==4
        mixbin=(a==6 or int(nsmall*ratio)>int((nsmall-1)*ratio))
        for bins,name in [(best,'best'),(res,'reserve')]:
            if name=='best':
                pairs=[(-load,i) for i,load in enumerate(bins) if load+a<=10]
                j=min(pairs)[1] if pairs else len(bins)
            else:
                j=next((i for i,load in enumerate(bins) if pool[i]==mixbin and ((mixbin and load==10-a) or (not mixbin and load==4))),len(bins))
            if j==len(bins):
                bins.append(0)
                if name=='reserve': pool.append(mixbin)
            bins[j]+=a
            assert (j+1,10-bins[j],len(bins))==tuple(getattr(f,name+'_'+col) for col in ['bin','remaining','count'])
        count+=1
    assert int(row['best_bins'])==len(best) and int(row['reserve_bins'])==len(res)
    assert int(row['offline'])==max(len(arrivals)-nsmall,ceil(len(arrivals)/2))
for s in summaries:
    group=[r for r in rows if (r['p_large'],r['order'])==(s['p_large'],s['order'])]
    vals=[100*(int(r['best_bins'])-int(r['reserve_bins']))/512 for r in group]
    rng=random.Random(8417)
    qs=quantiles([sum(vals[int(rng.random()*32)] for _ in range(32))/32 for j in range(5000)],n=40,method='inclusive')
    assert all(abs(x-float(s[k]))<1e-12 for x,k in zip([mean(vals),qs[0],qs[-1]],['mean_delta','ci_low','ci_high'])), (qs[0],qs[-1],s)
history=[4]; arrivals=[4]*4; frames=replay(history,arrivals)
forged=[f._replace(best_bin=j,best_remaining=6,best_count=j) for j,f in enumerate(frames,1)]
print('full-frame policy comparisons', count*2,'all equal; histogram pairs',len(histograms),'bootstrap cells',len(summaries))
print('false-valid Best Fit trace:',str(frames[-1].best_count)+'→'+str(forged[-1].best_count), 'audit returned',audit(history,arrivals,forged))
```

</details>
