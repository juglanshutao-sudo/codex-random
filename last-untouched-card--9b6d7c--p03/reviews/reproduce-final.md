# P03 独立复现与反例终验

首次命中分布、提前一张停止的反例以及反向洗牌逐排列计数均通过。

批次 20261202-9b6d7c。评审任务 `/root/review_reproduce`。从提交 `e761d4ac22549651ac87c1efd7030c8474753537` 的项目树 `16af7e41bb2a63d2efe6dbc94afb70261850094e` 通过 git ls-tree 和 git cat-file 逐个导出到同一空临时根目录。Linux 6.18.64 x86_64，Python 3.12.14。独立数值验证环境另有 NumPy 2.3.5、SciPy 1.17.0、SymPy 1.14.0。

## 复验与独立观察

从冻结源码重跑 450 个停时格、443400 项联合计数和 150 个反向格；两份研究表与冻结件逐字节相同。固定步扫描的五张原表、两份四张牌门槛示例各自的两张表也逐字节相同。故障注入在普通及 -O 模式都返回 1；两个模式均产生零份新表、零条通过回执。11 项单测通过。

独立直接枚举五张牌 t=0…7 的全部 97656 条历史（各长度分别计数）。给定标签词，从右到左保留不同标签后附上未触牌初序，得到终局。用前 t−1 个与前 t 个标签集合的大小直接判定首次命中。对 r=3、4、5，恰停与生存历史的计数在 24 格均与导出表相同。有命中的时刻，r=3 的条件总变差均为 1/2，r=4 和 5 均为 0。在 t=7 三个门槛的命中历史数分别为 1860、10800、7800。r=4 恰停时，120 个终局各占 90 条。没有命中的格子保留空条件值。

另将每条相同长度的词重新解释为插入位置，按从顶牌摘下再按位置插入的规则计数。对于五张牌的全部 120 个终局、所有八个时刻，前向频数等于逆排列在反向链的频数。同名排列频数有差异的个数依次为 0、6、28、68、68、68、68、68，与 reverse-kernel.csv 吻合。

## 复跑命令

在冻结项目目录执行以下命令。

```sh
python -B -m unittest -q
python -B -O stopping_study.py --out ../stop03
python -B experiment.py --out ../out03
python -B checks/validation_modes.py
python -B stopped.py examples/four.json --target 2 --out ../s23
python -B stopped.py examples/four.json --target 3 --out ../s33
```

在项目的同级目录保存并运行下面的 `final03.py`。命令为 `OPENBLAS_NUM_THREADS=1 python -B final03.py`。V1 独立反例脚本和原始失败值另见 [初评](reproduce-v1.md)。

```python
import csv,itertools,math,pathlib
from collections import Counter
from fractions import Fraction as F
base=pathlib.Path(__file__).parent
st={(int(r['target']),int(r['step'])):r for r in csv.DictReader((base/'stop03/first-hit-sweep.csv').open()) if r['n']=='5'}
rv={int(r['step']):r for r in csv.DictReader((base/'stop03/reverse-kernel.csv').open()) if r['n']=='5'}
n=5;deck=tuple(range(n));orders=list(itertools.permutations(deck))
for t in range(8):
 fwd,rev=Counter(),Counter()
 hits={k:Counter() for k in [3,4,5]}; survival=Counter()
 for w in itertools.product(deck,repeat=t):
  k=len(set(w));prev=len(set(w[:-1]))
  prefix=tuple(dict.fromkeys(reversed(w)))
  east=prefix+tuple(i for i in deck if i not in prefix)
  fwd[east]+=1
  west=list(deck)
  for j in w: west.insert(j,west.pop(0))
  rev[tuple(west)]+=1
  for target in hits:
   if k<target: survival[target]+=1
   if t and k==target and prev==target-1:hits[target][east]+=1
 assert all(fwd[o]==rev[tuple(o.index(i) for i in deck)] for o in orders)
 assert sum(fwd[o]!=rev[o] for o in orders)==int(rv[t]['same_label_mismatches'])
 for k,c in hits.items():
  r=st[k,t]; total=sum(c.values())
  assert int(r['hit_words'])==total and int(r['surviving_words'])==survival[k]
  if total:
   tv=sum(abs(F(c[o],total)-F(1,120)) for o in orders)/2
   assert tv==F(r['conditional_tv']) and (tv==F(1,2) if k==3 else tv==0)
 print('n,t',n,t,'hits',[sum(hits[k].values()) for k in hits], 'reverse mismatch',rv[t]['same_label_mismatches'])
```
