# P02 方法终审

**通过**。冻结提交 `1a2ce00c1084bcb737114e9d6b3a7d58231e3df1`，CPython 3.12.14，独立 git archive 目录。

两种原始伪造均已重放。四个小件全部开新箱的 Best Fit 轨迹在第 2 件被拒，输出 `wrong best policy placement at step 2: expected bin 1`。历史 [4,4,6]、同样四个小件的预留轨迹伪造为 [1,1,2,3]，第 2 件输出 `wrong reserve policy placement at step 2: expected bin 2`。新审计器用独立逐箱扫描实现最紧可用空间与先开箱裁决，并按累计分配额推导预留池。原先可通过的伪造现已关闭。仓内 `python -B -m unittest -q` 通过 10 项。

V3 的 256 行逐字段保留 V1 的原始种子、历史、顺序摘要与两法成绩。固定率一的成本独立等于 max(小件数,大件数)，每行均一致；两项对 Best Fit 的效果差等于历史增量。8 个格子的配对种子均值、5000 重抽两侧端点全部一致。参照率全程不看测试货流，顺序效应相同的两行未被合并成独立观测。所得收益只相对于选定常数。运行 `PYTHONPATH=. python -B /tmp/finalmethod02.py`。

<details>
<summary>独立参考程序</summary>

```python
from pathlib import Path
from csv import DictReader
from packing import replay,audit
from statistics import mean,quantiles
from random import Random
r=Path('evidence')
v1=list(DictReader((r/'v1/raw.csv').open()));v3=list(DictReader((r/'v3/raw.csv').open()));summary=list(DictReader((r/'v3/summary.csv').open()))
for old,new in zip(v1,v3,strict=True):
    assert all(new[k]==v for k,v in old.items())
    fixed=max(int(new['large']),int(new['small']))
    assert int(new['fixed_bins'])==fixed
    assert float(new['history_gain'])==(fixed-int(new['reserve_bins']))*100/512
    assert abs(float(new['fixed_vs_best'])+float(new['history_gain'])-float(new['delta_per_100']))<1e-12
for s in summary:
    vals=[float(row['history_gain']) for row in v3 if (row['p_large'],row['order'])==(s['p_large'],s['order'])]
    rr=Random(8417); qs=quantiles([sum(vals[int(rr.random()*32)] for _ in range(32))/32 for _ in range(5000)],n=40,method='inclusive')
    assert all(abs(a-float(s[k]))<1e-12 for a,k in [(mean(vals),'mean_history_gain'),(qs[0],'ci_low'),(qs[-1],'ci_high')])
def must_fail(h,s,edits):
    f=replay(h,s);g=[x._replace(**e) for x,e in zip(f,edits,strict=True)]
    try: audit(h,s,g)
    except ValueError as e: print(e)
    else: raise RuntimeError('forgery passed')
must_fail([4],[4]*4,[dict(best_bin=j,best_remaining=6,best_count=j) for j in range(1,5)])
must_fail([4,4,6],[4]*4,[dict(reserve_bin=b,reserve_remaining=r,reserve_count=n) for b,r,n in [(1,6,1),(1,2,1),(2,6,2),(3,6,3)]])
print('256 identical original study rows; 256 fixed costs, all 8 paired interval checks passed')
```

</details>
