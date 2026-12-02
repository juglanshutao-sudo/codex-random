# P03 House Step — 方法与实现独立审查

批次 20261202-a83f6b，审查人为 method，审查对象为 df2dae11e5334276b462fe9e6701539af8196263，CPython 3.12.14。git archive 取得冻结代码。审查涵盖 PROTOCOL、README、house.py、census.py、verify.py、单元测试与三项原始证据。

**发布数字与最小证书正确，V1 证书验证器需修复。** 原始证据有 99,708 个唯一 (权重, 席数) 转移、3,561 个权重组、2,968 组去重比例。H1 与 H2 使用相同转移总体。各方法都以同一固定组序打破平局。生产 Hamilton 用整数除法，Webster 用优先值交叉乘法。独立审查从全部 2,990 个原始失席事件出发，用六种组优先序重算。1,649 个严格事件、521 个未跨截线并列事件在六种顺序下都仍有组失席。820 个截线并列失席事件均可在至少一个替代顺序中消失。这是现有失席事件的敏感性检查，不能直接当作其他顺序下的事件总数。以完整优先序表重建四个最小证书，Webster 的 round winners、最后优先值和双阶段数量与发布文件一致。原 7 项测试通过。

**M1，损坏的最小证书也会审核通过。** 对冻结证据副本执行以下命令，同时清空 strict 的阶段并填入不可能的 Webster 证词。即使已经缺失 Hamilton 两个端点和完整逐席证据，`verify.py` 仍返回状态 0，输出全量通过。源于 `zip(cert["stages"], ...)` 静默截断，且未检查 `Webster_round_winners`、`Webster_priorities_at_h`。请 P03 负责人补上阶段数量以及两个字段的独立精确校验，并以损坏输入测试。应保留上述原始结论，并用新提交复核修补后的工具。

```sh
cp -a evidence/v1 /tmp/house-method-tampered
python -B - <<'PY2'
import json
from pathlib import Path
p=Path('/tmp/house-method-tampered/first.json')
d=json.loads(p.read_text())
d['strict']['stages']=[]
d['strict']['Webster_round_winners']=['C']*9
d['strict']['Webster_priorities_at_h']=['0/0']
p.write_text(json.dumps(d))
PY2
python -B verify.py /tmp/house-method-tampered
```

实测末行：

```text
Verified 3561 triples, 2968 ratios, 99708 transitions, 4 minimum certificates and both hypothesis decisions.
```

将下列独立检查保存为 /tmp/method_p03.py，运行 `python -B /tmp/method_p03.py`。实测：

```text
checked 99708 distinct transitions, 3561 weight vectors, 2968 reduced ratios, 4 uncorrupted certificates
Six-order sensitivity: {'strict': 1649, 'sensitive_strict': 0, 'cutoff': 820, 'sensitive_cutoff': 820, 'other': 521, 'sensitive_other': 0}
```

<details>
<summary>独立参考程序</summary>

```python
import csv, gzip, json
from math import gcd
from fractions import Fraction
from collections import Counter
from itertools import permutations
from pathlib import Path
p=Path('evidence/v1'); totals=Counter(); unique=set(); groups=set(); ratios=set(); witnesses={}
with gzip.open(p/'transitions.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        w=tuple(int(row[k]) for k in 'abc'); h=int(row['h']); key=(w,h)
        assert key not in unique; unique.add(key); groups.add(w); ratios.add(tuple(x//gcd(*w) for x in w))
        if not row['H_losers']: continue
        cats={row['tie_before'],row['tie_after']}
        kind='cutoff' if 'cutoff' in cats else 'other' if 'other' in cats else 'strict'
        def allocation(n,order):
            floors,rems=zip(*(divmod(n*x,sum(w)) for x in w)); left=n-sum(floors)
            wins=sorted(order,key=lambda i:-rems[i])[:left]
            return tuple(int(i in wins)+floors[i] for i in range(3))
        avoids=False
        for order in permutations(range(3)):
            seats,after=allocation(h,order),allocation(h+1,order)
            if not any(x>y for x,y in zip(seats,after)): avoids=True
        totals[kind]+=1; totals['sensitive_'+kind]+=avoids
        witnesses.setdefault(kind,(w,h)); witnesses.setdefault('any',(w,h))
refs=json.loads((p/'first.json').read_text())
for kind,(w,h) in witnesses.items():
    cert=refs[kind]; assert tuple(cert['weights'])==w and len(cert['stages'])==2
    priority=sorted([(Fraction(2*s+1,x),i) for i,x in enumerate(w) for s in range(h+1)])
    wins=[i for _,i in priority[:h+1]]
    assert ['ABC'[i] for i in wins]==cert['Webster_round_winners']
    assert [f'{x}/{2*wins[:h].count(i)+1}' for i,x in enumerate(w)]==cert['Webster_priorities_at_h']
print(f'checked {len(unique)} distinct transitions, {len(groups)} weight vectors, {len(ratios)} reduced ratios, {len(refs)} uncorrupted certificates')
print('Six-order sensitivity:', dict(totals))
```

</details>
