# P03 方法终审

**通过**。冻结提交 `73e974402a71175cafbbeaed0cbe65ceed235de7`，CPython 3.12.14，独立 git archive 目录。

复用原始篡改，将 strict 的 stages 清空、Webster_round_winners 改成 9 个 C、Webster_priorities_at_h 改为 [“0/0”]。在该副本上实际运行 `python -B verify.py <副本>`，退出 1，末行 `ValueError: strict: incorrect stages`。分别只改一个字段时也会遭拒；三个字段独立重建，无效见证不能通过。原有四个正确证书、两种分母和 99,708 个转移仍通过审核。

`python -B -m unittest -q` 通过 11 项；`python -B verify_orders.py evidence/v3` 输出 99,708 行、598,248 个固定顺序结果与四个最小见证皆通过。独立参考程序在同一权重/席数对的两个端点施加相同组序，保留 A/B/C 身份；新普查包括原来的 ABC 无失席但替换顺序会出事的情形。全部六序均失席为 2,170 次，ABC 失席可消解的有 820 次，ABC 保席但其他顺序可失席有 907 次。此前审查发现的证书完整性缺陷已关闭。运行 `PYTHONPATH=. python -B /tmp/finalmethod03.py`。

<details>
<summary>独立参考程序</summary>

```python
import csv,gzip,json
from itertools import permutations
from collections import Counter
from pathlib import Path
from copy import deepcopy
from verify import oracle,verify_certificate
p=Path('evidence/v1/first.json');good=json.loads(p.read_text())['strict'];w=tuple(good['weights']);h=good['stages'][0]['h']; states=list(oracle(w))
for field,defect in [('stages',[]),('Webster_round_winners',['C']*9),('Webster_priorities_at_h',['0/0'])]:
    bad=deepcopy(good);bad[field]=defect
    try: verify_certificate('strict',bad,w,h,states[h-3],states[h-2])
    except ValueError as e: print(e)
    else: raise RuntimeError('mutation passed')
keys=[''.join(order) for order in permutations('ABC')]; hist=Counter()
lastw=None
with gzip.open('evidence/v3/orders.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        w=tuple(int(row[k]) for k in 'abc'); h=int(row['h'])
        def alloc(n):
            floors,rems=zip(*(divmod(x*n,sum(w)) for x in w)); slots=n-sum(floors)
            out={}
            for order in keys:
                winners=sorted(range(3),key=lambda i:(-rems[i],order.index('ABC'[i])))[:slots]
                out[order]=[x+int(i in winners) for i,x in enumerate(floors)]
            return out
        if w!=lastw: old=alloc(h)
        new=alloc(h+1);m=0
        for k in keys:
            losers=''.join(c for c,b,a in zip('ABC',old[k],new[k]) if b>a)
            assert losers==row[k]
            m+=bool(losers)
        hist[m]+=1;old=new;lastw=w
print('598248 outcomes',sorted(hist.items()))
```

</details>
