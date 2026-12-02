# P02 分层果园 · 方法与实现独立评审

批次 20261201-68f0cdf3。评审任务 /root/audit_method。冻结 V1 提交 `f9142397d50566ee7708dea6f087d35ad68181d0`。从该版本项目目录以 CPython 3.12.14 运行 `python -m unittest discover -v`。评审没有改动研发项目。

**判断。** 8 个自带测试均通过。H1/H2 的判定、解析参照和四个主要自助区间均可独立复算。每一条件中的 IID 与普通强度一随机 LHS 都恰用 n 个模型输出，随机种子包含方法标签。跨交互份额的相同设计被复用，因此每个条件是 1,024 个重复，不能将跨份额的行直接合并作独立重复。

**独立结果。** 核对全部 18,432 行的调用数，并从估计量重算所有 18 个方差比。每个条件选重复 0、713、1023，按散列种子重新生成两种方法的坐标，再依公式求值，合计 108 个方法/条件/重复组合。LHS 所有轴均覆盖完整层号。四个主比较独立使用双遍中心化方差及 511 次配对重抽，所得比值与 95% 端点如下。

| d | n | 交互份额 | 估计比 | 95% 区间 | 理论比 |
|---|---|---|---|---|---|
| 2 | 4 | 1 | 1.341421 | 1.213351–1.497825 | 1.292969 |
| 8 | 4 | 1 | 1.279633 | 1.139524–1.447027 | 1.292969 |
| 2 | 16 | 0 | 0.004149 | 0.003662–0.004701 | 0.003906 |
| 8 | 16 | 0 | 0.003992 | 0.003519–0.004465 | 0.003906 |

普通 LHS 异行坐标的协方差等于 −(n+1)/n²。同一对轴的异行乘积协方差是该数的平方，独立轴对的交叉项为零，得到协议理论比。以上是给定函数族的有限样本结论，逐条件区间未校正跨条件推断。

**M1（中，自定义实验可视化）。** 使用 README 的 d=4、n=7 示例完成实验，summary.csv 有三条非空结果，随后用通用入口绘图。程序退出 0，但 SVG 图例只有 d=2、d=8，三个面板均无数据标记或预算刻度 7。plot.py 固定按 d=2、8 筛行，轴与理论线又取最后一个维度的数据，范围也写死。给使用者的图可能与实际运行条件相反；正式归档的标准网格图覆盖全部主要点。建议从 CSV 推导维度与各预算并根据端点定轴，或对不支持的输入明确报错。请用下列自定义表作回归。

```sh
python study.py run /tmp/orchard-review-unique --dimensions 4 --budgets 7 --seed 43 --replicates 128 --resamples 127
python plot.py /tmp/orchard-review-unique/summary.csv /tmp/orchard-review-unique/check.svg
```

<details>
<summary>独立核算脚本（保存到临时位置，在该项目目录运行）</summary>

```python
from pathlib import Path
import random,hashlib,csv,statistics,math,json
p=Path('.')/'evidence/main'
stats=list(csv.DictReader((p/'summary.csv').open()))
for row in stats:
 d,n,s=int(row['d']),int(row['n']),float(row['share'])
 data=list(csv.DictReader((p/'raw'/f'd{d}-n{n}-s{int(s*100):03d}.csv').open()))
 assert all(int(r['iid_calls'])==n==int(r['lhs_calls']) for r in data)
 for i,r in enumerate(data):
  assert i==int(r['replicate'])
  if i in (0,713,1023):
   for typ in ('iid','lhs'):
    seed=int(hashlib.sha256(f'20261201/{d}/{n}/{i}/{typ}'.encode()).hexdigest()[:32],16)
    rng=random.Random(seed)
    if typ=='iid': points=[[rng.random() for _ in range(d)] for _ in range(n)]
    else:
     cols=[]
     for _ in range(d):
      strata=list(range(n));rng.shuffle(strata)
      col=[(k+rng.random())/n for k in strata]
      assert sorted(int(x*n) for x in col)==list(range(n))
      cols.append(col)
     points=zip(*cols)
    vals=[]
    for pt in points:
     z=[math.sqrt(12)*(x-0.5) for x in pt]
     val=2+math.sqrt((1-s)/d)*sum(z)+math.sqrt(s/(d//2))*sum(z[k]*z[k+1] for k in range(0,d,2))
     vals.append(val)
    assert math.isclose(statistics.fmean(vals),float(r[typ+'_est']),rel_tol=1e-14)
 a,b=([float(r[k+'_est'])-2 for r in data] for k in ('iid','lhs'))
 v=statistics.variance(b)/statistics.variance(a)
 theory=(1-s)/n**2+s*(1+(n-1)*((n+1)/n**2)**2)
 assert math.isclose(v,float(row['ratio'])) and math.isclose(theory,float(row['theory_ratio']))
 if (n,s) in ((4,1),(16,0)):
  seed=int(hashlib.sha256(f'20261201/bootstrap/{d}/{n}/{s}'.encode()).hexdigest()[:32],16)
  rng=random.Random(seed); inds=list(range(len(a)))
  vs=[]
  for _ in range(511):
   ix=rng.choices(inds,k=len(inds))
   xx=[a[i] for i in ix]; yy=[b[i] for i in ix]
   meanx=statistics.fmean(xx); meany=statistics.fmean(yy)
   vs.append(sum((e-meany)**2 for e in yy)/sum((e-meanx)**2 for e in xx))
  ends=statistics.quantiles(vs,n=1000,method='inclusive')
  lo,hi=ends[24],ends[974]
  assert math.isclose(lo,float(row['ci_low']),rel_tol=1e-12) and math.isclose(hi,float(row['ci_high']),rel_tol=1e-12)
  print(d,n,s,v,lo,hi,theory)
print('all 18432 budgets/estimator reconciliation; 108 fresh designs; 18 ratios; 4 percentile intervals')
```

</details>
