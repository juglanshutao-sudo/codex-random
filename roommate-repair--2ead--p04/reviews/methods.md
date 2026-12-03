# P04 室友偏好修订谱 · 方法与实现独立审查

审查者 `/root/research_method`，于 2026-12-03 使用同一云机独立重建基线和附加探针。审查者未实现或修改项目代码。本记录绑定下列V1源码与数据。环境为 Linux、CPython 3.12.14。

**结论：在声明范围内获得支持。** 固定配对的分支算法只增加搭档提升量。原阻挡边至少须在一端翻转该候选人与搭档的相对位置，该行必须付出至少等于原始位差的相邻交换数。一个人负责若干边时，最大位差是该行的下界；把搭档前移相应位数就达到该下界，同时保留先前不阻挡的边。因此固定配对的分支穷尽至少同样便宜的提升方案，允许任意配对的最优值是各固定最优值的最小值。排序须严格完整，每步费用须相等。

**基线。** 四人 BFS 直接在 1,296 个档案的无向邻位交换图上求距，固定和自由目标各自设置源集合，与较优解的结构假设相互独立。六至十人原研究以全配对枚举检验原始稳定性，此对照单独只能区分零和正成本；对已验证的一步证书，它还给出最优性的下界。按同个种子产生的两种条件构成配对样本。文中没有把两组结果当作独立人群或一般人群的估计。

**六人新增的独立最优核验。** 种子 8341，生成 24 份六人严格档案，每份测试全部 15 个固定配对。对每一行列出全部 5! 种新次序，以与原次序之间的逆序数计费。对“比搭档更受偏好者集合”相同的次序，只保留费用最小者。逐人组合时排除两人仍互列于优于搭档的集合之中的情形。此参照允许一切行排列，未用作者的搭档前移或覆盖边分支。360 次固定目标和 24 次自由目标最优费用全匹配。固定费用覆盖 0 至 10，距离 10 的一个实例也一致。原始频数见下方。一般参数规模的正确性取决于归约证明，六人掩码枚举只直接核验列出的输入。

**复现。** 生成的 `four.csv`、`sizes.csv`、`summary.json` 全部与入库数据逐字节相同，单元测试 3 项通过。没有发现需修正的方法性问题。

```sh
python -B study.py --out /tmp/roommate-methods-replay
cmp evidence/four.csv /tmp/roommate-methods-replay/four.csv
cmp evidence/sizes.csv /tmp/roommate-methods-replay/sizes.csv
cmp evidence/summary.json /tmp/roommate-methods-replay/summary.json
python -B -m unittest -q
```

## 受审文件 SHA-256

```text
96f07ae2e72b9dd22595e8eb90cd4c80f60dccb2a06cebe4d75907dbe4eff8bc  repair.py
4e2cc55221d58c6d1fa242b12860b26cae8faa97fa21cdd807184e9aaf539c7c  oracle4.py
076d090ab8b3034bdac2a4e785e10aeb25d8df0db3fe875cda0f9d4fd69d2c3c  study.py
75d849b9ca7f87a28bf8e5c2eaae4b4cee242cab13803173d8b75a03c34f8f53  test_cli.py
a1b1ad20def8fb51eed156fc65da4d9a1dfa8a0a180b3d474fd9de9614b0f193  docs/research.md
f17002db8031a3117450bf68997972cf063de414917762ccffa5147b8854ceba  evidence/summary.json
```

## 附加探针

以下各段可分别保存为临时 Python 文件，在项目根目录用 `PYTHONPATH=. python -B /path/to/probe.py` 运行。原始输出中的比较均由断言执行。

<details><summary>核验程序1</summary>

```python
from itertools import combinations,permutations
from collections import Counter
from random import Random
from repair import solve
rng=Random(8341)
def matchings(places):
    if not places: yield [];return
    for i in range(1,len(places)):
        for tail in matchings(places[1:i]+places[i+1:]): yield [(places[0],places[i])]+tail
def order_choices(row,mate):
    ix={v:i for i,v in enumerate(row)}
    choices={}
    for new in permutations(row):
        mask=sum(1<<v for v in new[:new.index(mate)])
        cost=sum(ix[a]>ix[b] for a,b in combinations(new,2))
        choices[mask]=min(choices.get(mask,100),cost)
    return sorted((c,m) for m,c in choices.items())
def unrestricted(rows,mates):
    opts=[order_choices(row,mates[i]) for i,row in enumerate(rows)]
    best=sum(len(row) for row in rows)
    masks=[]
    def visit(i,cost):
        nonlocal best
        if i==len(rows): best=min(best,cost);return
        for price,mask in opts[i]:
            if cost+price>=best:break
            if any((mask>>j)&1 and (old>>i)&1 for j,old in enumerate(masks)): continue
            masks.append(mask);visit(i+1,cost+price);masks.pop()
    visit(0,0)
    return best
counts=Counter();hist=Counter()
for _ in range(24):
    rows=[rng.sample([j for j in range(6) if i!=j],5) for i in range(6)]
    p={str(i):list(map(str,row)) for i,row in enumerate(rows)}
    costs=[]
    for m in matchings(list(range(6))):
        mates=[0]*6
        for a,b in m: mates[a]=b;mates[b]=a
        fixed=[[str(a),str(b)] for a,b in m]
        oracle=unrestricted(rows,mates)
        assert solve(p,fixed)['cost']==oracle
        counts['fixed']+=1;hist[oracle]+=1;costs.append(oracle)
    assert solve(p)['cost']==min(costs)
    counts['free']+=1
print(dict(counts),dict(sorted(hist.items())))
```

</details>

```text
{'fixed': 360, 'free': 24} {0: 30, 1: 40, 2: 65, 3: 60, 4: 63, 5: 41, 6: 30, 7: 19, 8: 7, 9: 4, 10: 1}
```
