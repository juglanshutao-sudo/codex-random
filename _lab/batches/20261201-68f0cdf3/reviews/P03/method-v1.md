# P03 消去秩册 · 方法与实现独立评审

批次 20261201-68f0cdf3。评审任务 /root/audit_method。冻结 V1 提交 `d0fe6318c091d35e716593effedc12669cf1e030`。从该版本项目目录以 CPython 3.12.14 运行 `python -m unittest discover -v`。评审没有改动研发项目。

**判断。** 8 个自带测试均通过。结构证书通过互不相交的匹配及等势边覆盖给出上下界。域上证书以非奇异子式为下界、以右核基上界夹出秩。算法使用模 p 的整数运算。研究在同一支撑、同一素数和相同抽样数下比较边上独立值与行列因子值，生成模型的不同正是实验变量。

**独立结果。** 对 1,568 个逐项枚举的二阶矩阵直接展开行列式，降秩分别为 8/16、64/256、216/1296。对原始 CSV 中全部 12,288 个四阶矩阵逐个恢复支撑和取值，独立展开全部 24 个带符号排列求行列式。行列式为零时另查左上三阶子式确认秩为 3。12 个条件各有 1,024 个不同的模型/种子/编号组合。四阶循环、独立模型按 F₅、F₁₁、F₃₁ 依次有 231、120、31 个降秩。因子模型三个条件均为 1,024 个降秩。上三角两模型共 6,144 个满秩。

**M1（中，结构秩解释）。** 在 F₂ 上运行下例。结构秩为 2，域上秩为 1，并且 F₂ 只有一个非零元，所以固定全非零零型之后，所有可用赋值中秩的最大值也是 1。README 开头的“零型允许多大的秩”会被理解为在指定域、本零型上可达到的最大值。后文的匹配上界是正确的。建议开篇明确结构秩是组合上界，给出 F₂ 反例并固定在回归中。

```sh
printf '%s\n' '{"ncols":2,"rows":[[1,1],[1,1]]}' | python ledger.py analyze /dev/stdin --prime 2
```

**M2（低，判据灵敏度）。** F₃₁ 的理论概率 1/30≈0.0333，小于预设 0.05 的绝对容差；即使该域在 1,024 次独立赋值中实测 0 次降秩，其频率仍能通过 H2 的该项。原始数据实际有 31 次。建议在解释 H2 时补出这条灵敏度边界，可同时借助原始计数、区间和组合证明判断。保留原假设与阈值可避免事后调整。

<details>
<summary>独立核算脚本（保存到临时位置，在该项目目录运行）</summary>

```python
from pathlib import Path
from itertools import permutations,combinations
from collections import Counter
import csv,gzip,math
p=Path('.')/'evidence'
def det(a):
 n=len(a)
 return sum(math.prod(a[i][q[i]] for i in range(n))*(-1)**sum(q[i]>q[j] for i in range(n) for j in range(i+1,n)) for q in permutations(range(n)))
with gzip.open(p/'exhaustive.csv.gz','rt') as fp:
 counts=Counter();seen=set()
 for r in csv.DictReader(fp):
  prime,a,b,c,d,rank=map(int,r.values()); assert all(0<x<prime for x in (a,b,c,d))
  key=(prime,a,b,c,d);assert key not in seen;seen.add(key)
  assert rank==1+(det([[a,b],[c,d]])%prime!=0)
  counts[prime,rank]+=1
 print('exact',len(seen),counts)
with gzip.open(p/'samples.csv.gz','rt') as fp:
 counts=Counter();seen=set();block=Counter()
 for r in csv.DictReader(fp):
  name=r['support'];prime=int(r['prime']); model=r['model']; key=(name,prime,model,int(r['seed']),int(r['trial']))
  assert key not in seen and 0<=key[-2]<4 and 0<=key[-1]<256
  seen.add(key)
  values=list(map(int,r['nonzero_values_row_major'].split()))
  assert all(0<x<prime for x in values)
  ii=iter(values)
  A=[[next(ii) if (i<=j if name=='triangle4' else j in (i,(i+1)%4)) else 0 for j in range(4)] for i in range(4)]
  assert next(ii,None) is None
  dr=det(A)%prime
  if dr: rank=4
  else:
   assert det([row[:3] for row in A[:3]])%prime!=0
   rank=3
  assert rank==int(r['field_rank']);counts[name,prime,model]+=rank<4
  block[name,prime,model]+=1
 assert len(seen)==12288 and all(v==1024 for v in block.values())
 print('sampled',len(seen),counts)
```

</details>
