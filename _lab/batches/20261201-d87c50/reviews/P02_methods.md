# P02 Forward Ledger 方法与实现复核

独立方法与实现审查者 `/root/designscan`，被审查的 V1 提交为 `a41e7f3f312614de594fba005d7d682b4056be97`。所有命令针对这个提交的独立 `git archive` 副本运行。环境为 Linux x86_64、CPython 3.12.14。

已读 `docs/protocol.md`、`forward.py`、`ledger.py`、`experiment.py`、`test_forward.py` 及四个结果文件。运行 `python -B -m unittest -q`（6 项）、`python -B ledger.py experiment --out /tmp/orbit-ledger-method-run`、`diff -qr evidence/results /tmp/orbit-ledger-method-run`，最后一条零差异。

另采用**逆向**有理数递推，从末状态向起点积分，再与 90 位十进制对数比较。30 个新三状态模型 × 16 条序列 × 3 种方法 × 2 种布局共 2,880 次核对，最大有限误差 1.7763568394002505e-15，零与正概率分类全部吻合。这支持状态索引方向、终端求和及结构零的处理。冻结的稀有流/普通流的最早失败采样长度为 512/2048，稀疏计数为边访问次数。

**要求修复：可表示的次正规正输入。** README 允许单个正输入概率舍入后非零。模型 `3/10**324` 舍入为最小正浮点数，转为对数前的相对误差很大。单步十进制结果 −744.9389578414027，对数算法 −744.4400719213812，误差 0.49888592002150745；重复 10 步误差 4.988859200216211。建议由精确权重直接计算次正规范围内的对数，令 raw 与 scaled 继续展示其固有舍入。复查单步与十步误差 ≤1e−8、精确结构零以及原有登记实验。

```python
from forward import Model, decimal_log, forward
m = Model([1], [[1]], [[3, 10**324 - 3]])
for k in (1, 3, 10):
    print(k, decimal_log(m, [0]*k), forward(m, [0]*k, 'log').logp)
```

## 可重跑的独立核对

在项目目录以 `python -B` 执行下列代码。

```python
from fractions import Fraction
from random import Random
from itertools import product
from decimal import Decimal,localcontext
import math
from forward import Model,forward
rng=Random(404)
maxerror=0; total=0
for run in range(30):
 def row(n):
  weights=[rng.randrange(5) for _ in range(n)]
  if not any(weights): weights[0]=1
  return weights
 m=Model(row(3),[row(3) for _ in range(3)],[row(2) for _ in range(3)])
 for seq in product(range(2),repeat=4):
  beta=[Fraction(1)]*3
  for sym in reversed(seq[1:]):
   beta=[sum(m.a[i][j]*m.b[j][sym]*beta[j] for j in range(3)) for i in range(3)]
  q=sum(m.pi[i]*m.b[i][seq[0]]*beta[i] for i in range(3))
  with localcontext(prec=90): log=float((Decimal(q.numerator)/Decimal(q.denominator)).ln()) if q else -math.inf
  for method in ('raw','scaled','log'):
   for layout in ('full','nonzero'):
    x=forward(m,seq,method,layout).logp
    assert (x==-math.inf)==(not q)
    if q: maxerror=max(maxerror,abs(x-log))
    total+=1
print("backward exact oracle",total,"comparisons, maximum error",maxerror)
```
