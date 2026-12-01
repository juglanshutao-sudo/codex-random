# P03 · 独立复现与反例评审

**结论：实验结果可复现，证书核验暂缓通过。** 提交 df2dae11e5334276b462fe9e6701539af8196263；CPython 3.12.14，Linux。使用归档中的源文件和空白目录。

```bash
tmp=$(mktemp -d)
git -C /workspace/lab archive df2dae11 house-step--a83f6b--p03 | tar -xf - -C "$tmp"
cd "$tmp/house-step--a83f6b--p03"
export PYTHONDONTWRITEBYTECODE=1
python -B -m unittest -v
python -B census.py case 1 3 5 4
python -B census.py census ../run
python -B verify.py ../run
diff -qr evidence/v1 ../run
```

$tmp 是已创建的空临时目录。7 项测试通过。汇总、首例证书、压缩原始数据全部逐字节一致。正常核验 stdout 为 `Verified 3561 triples, 2968 ratios, 99708 transitions, 4 minimum certificates and both hypothesis decisions.` 逐步样例中，Hamilton 为 (1,1,2) → (0,2,3)，Webster 为 (1,1,2) → (1,2,2)。Hamilton 的 2,990 次失席与 Webster 的零次一致。按最简比例去重后有 83,104 转移。

**换平局规则。** 我独立枚举六个固定群体优先次序，再用整数余数重建所有席次。ABC、ACB、BAC、BCA、CAB、CBA 的 Hamilton 失席总数分别是 2,990、2,990、2,778、2,967、2,761、2,967。每种次序的严格失席次数都是 1,649，严格首例都是权重 (1,3,5) 的 4→5 席。原文正确限定了普通失席计数与优先次序的关系。

**缺陷 / 负责人：P03 实现维护者。** 在再生证据的副本里删去严格首例的两个阶段，另将普通首例的 Webster 得主序列替换成五个 C、末次优先值换为三个 bogus。执行 `python -B verify.py ../tamper` 仍以 0 退出，并打印四个证书均获验证。固定版本用 zip 遍历阶段，空的或不完整的 stages 会跳过校验，而且没有验证两项 Webster 证书字段。这使损坏的可重放过程看起来已经得到独立证实；正常普查表和假设判定经本次复现正确。可复现的最小修改为：

```python
from pathlib import Path
import json, shutil
d = Path('../tamper')
shutil.copytree('../run', d)
p = d / 'first.json'
j = json.loads(p.read_text())
j['strict']['stages'] = []
j['any']['Webster_round_winners'] = ['C'] * 5
j['any']['Webster_priorities_at_h'] = ['bogus'] * 3
p.write_text(json.dumps(j))
```

修复应要求阶段数恰为 2，用独立的全局优先序重新生成每席得主及初始 h 后各组的优先值，将各字段与证书比对，新增三个损坏证书回归例。复验须对洁净证据退出 0、对每项单独篡改退出非零。

## 独立计算复核源码

在上文项目临时目录旁将以下代码保存为 independent.py，在项目目录执行 `PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python -B ../independent.py`。先按上述命令生成 ../run。可直接复制同目录的 P03-replication-check.py 作为 independent.py。

```python
import csv, gzip, itertools, math
from collections import Counter
orders=list(itertools.permutations((0,1,2)))
counts=Counter(); strict=Counter();first={}; unique=set()
for w in itertools.combinations_with_replacement(range(1,49),3):
    total=sum(w)
    if not 8<=total<=50:continue
    unique.add(tuple(a//math.gcd(*w) for a in w))
    before=[None]*len(orders);oldstrict=False
    for h in range(3,32):
        base,rem=zip(*(divmod(h*a,total) for a in w))
        seats=h-sum(base)
        newstrict=len(set(rem))==3
        for j,order in enumerate(orders):
            val=list(base)
            for x in sorted(order,key=lambda i:-rem[i])[:seats]:val[x]+=1
            if h>3 and any(x>y for x,y in zip(before[j],val)):
                counts[order]+=1
                if oldstrict and newstrict:
                    strict[order]+=1
                    k=(total,*w,h-1)
                    first[order]=min(k,first.get(order,k))
            before[j]=val
        oldstrict=newstrict
print('unique ratios',len(unique),'raw loss totals and strict counts by priority',[(p,counts[p],strict[p]) for p in orders]);print('first strict across orders',set(first.values()))
assert counts[orders[0]]==2990 and len(unique)*28==83104 and set(strict.values())=={1649}
```
