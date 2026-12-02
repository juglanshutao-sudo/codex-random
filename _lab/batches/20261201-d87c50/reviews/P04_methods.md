# P04 Competing Clocks 方法与实现复核

独立方法与实现审查者 `/root/designscan`，被审查的 V1 提交为 `a41e7f3f312614de594fba005d7d682b4056be97`。所有命令针对这个提交的独立 `git archive` 副本运行。环境为 Linux x86_64、CPython 3.12.14。

已读 `PROTOCOL.md`、`clocks.py`、`study.py`、`test_clocks.py`、`test_study.py` 及观察记录、配对表、汇总表和决策表。运行 `python -B -m unittest -q` 通过 8 项。从 491,520 条原始观察重建 6,144 个舰队/时点估计，每组核实 320 个不同单位及风险集。两原因 AJ、总体生存和 1−KM 的最大差为 9.99e−16。以舰队为单位重算四个登记区间，最大端点误差 1.11e−16。所有实际登记样本同时支持两种估计，四项已公布决定成立。

**要求修复：单一估计目标被配对可用性连带删除。** 以 320 台设备全部在 t=1 死于原因 2 的合法舰队替换 strong 的重复 0。在 t=5 的首发故障分布已完整确定，AJ bearing=0、AJ controller=1、生存=0；原因特异 1−KM 因没有后续观测而不支持。现行 `write_analysis` 对每个指标统一取两种估计都有值的行，令仅需 AJ 的 H1 与需要配对的 H2 均显示 `invalid`，描述表也为 AJ 遗失一例。复查应让 H1 纳入 512 个有效 AJ，H2 判无完整配对支持，并在明细中区分二种估计的可用性。重复登记运行，当前所有行均受支持时须得出相同数值。

复现命令（项目目录）：

```python
from pathlib import Path
import csv, tempfile
from collections import defaultdict
from clocks import curve
from study import write_analysis
groups = defaultdict(list)
for row in csv.DictReader(open('results/fleets.csv')):
    for k in ('replicate','seed','horizon','n','at_risk'):
        row[k] = int(row[k])
    for k in ('aj','aj_other','survival','one_minus_km','truth','net_truth'):
        row[k] = float(row[k])
    if row['scenario'] == 'strong' and row['replicate'] == 0:
        p = curve([(1, 2)]*320).at(row['horizon'])
        row.update(zip(('at_risk','aj','aj_other','survival','one_minus_km'),p))
    groups[row['scenario'],row['horizon']].append(row)
with tempfile.TemporaryDirectory() as d:
    write_analysis(groups,Path(d))
    print(Path(d,'decisions.csv').read_text())
```

## 可重跑的独立核对

在项目目录以 `python -B` 执行下列代码。

```python
from collections import defaultdict
from csv import DictReader
import gzip,itertools,math,statistics
observed=DictReader(gzip.open('results/observations.csv.gz','rt'))
endpoints=iter(DictReader(open('results/fleets.csv')))
cnt=0
worst=0
errors=defaultdict(list)
for key,fleet in itertools.groupby(observed,key=lambda r:(r['scenario'],int(r['replicate']))):
 data=[(float(r['time']),int(r['cause']),int(r['unit'])) for r in fleet]
 assert sorted(i for t,c,i in data)==list(range(320))
 times=sorted(set(t for t,c,i in data))
 counts=defaultdict(lambda:[0,0,0])
 for t,c,i in data: counts[t][c]+=1
 risk=320; ranks=[]; survival=net=1.; causes=[0.,0.]
 tix=0
 for h in [1,2,3,5]:
  while tix<len(times) and times[tix]<=h:
   t=times[tix]; a,b,c=counts[t]
   causes=[causes[0]+survival*b/risk,causes[1]+survival*c/risk]
   survival*=1-(b+c)/risk;net*=1-b/risk
   risk-=a+b+c;tix+=1
  r=next(endpoints);at=sum(t>=h for t,c,i in data)
  assert (r['scenario'],int(r['replicate']))==key and int(r['horizon'])==h and int(r['at_risk'])==at
  worst=max(worst,*(abs(a-float(r[k])) for a,k in zip([*causes,survival,1-net],['aj','aj_other','survival','one_minus_km'])))
  if h==5:
   truth=float(r['truth']);a=causes[0];b=1-net
   errors[key[0]].append((a-truth,abs(b-truth)-abs(a-truth),b-a))
  cnt+=1
assert next(endpoints,None) is None
print("fleet endpoints",cnt,"max error",worst)
for row,j in zip(DictReader(open('results/decisions.csv')),[0,1,2,0]):
 data=[r[j] for r in errors[row['scenario']]]
 z=statistics.NormalDist().inv_cdf(.99375)
 bounds=[statistics.mean(data)+sgn*z*statistics.stdev(data)/math.sqrt(len(data)) for sgn in (-1,1)]
 print(row['id'],bounds,max(abs(v-float(row[k])) for v,k in zip(bounds,['lower','upper'])))
```
