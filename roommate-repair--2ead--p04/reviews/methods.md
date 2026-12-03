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

## V3 终审补记 · 可组合的下界与一步邻居

2026-12-03，`/root/research_method` 独立复验。结论为在声明范围内获得支持。一个偶数人组的每一名成员都须先列出其他全部组员，并且组内偏好本身不存在稳定完美配对。若没有动这个组的任何一行，向外配出的人数必为偶数。只要有两人外配，他们就互为阻挡；全员内配时仍有内部阻挡。它给出“至少改该组一行”的证据。不相交组的这些要求必须分别付费。原八人例中，八人全集也是一个不稳定的封闭组，但它与两个四人组都重叠，不能把下界从 2 加为 3。算法以已占用的成员集合为状态求最大的互斥组族。

**下界可以低于实际最优。** 将八人样例仅 A 行的第三、第四名 D 与 E 对调，成为 B、C、E、D、F、G、H。计算得下界 1。独立列出该档案和全部 48 个一步邻居，对每份档案枚举 105 种配对；它们全都欠缺稳定解。再独立重放求解器的两步轨迹，按双方次序逐对检查，无阻挡。因此真实最优值仍为 2。原八人例的 48 个一步邻居中有 20 个的界降到 1，余下 28 个保持 2。任一编辑只动一行，只可能触及一个已选互斥组，所以从界为 k 的档案出发，经过一步后的界至少是 k−1；反向交换也成立。本次反例区分“界改变一单位”和“最优值改变一单位”。

**十人、外部偏好不对称。** 在原两组外另添 I、J。原组员依然首先排列三名组内人，其后的所有人以固定种子 92017 随机排序。两名新增者都把原八人排在对方之前。下界工具仍给出 A–D 与 E–H 两个不相交组。原档案和 80 个一步邻居各用全部 945 个配对检查，均无稳定解；求解器给出的两步轨迹在独立交换和阻挡检查中成立，精确费用为 2。一般档案仅凭组数可得下界，达到它需要另给同费用的可行证书。因全集也可入选，在本项目严格、完整且偶数人的定义下，零下界恰对应已经具有稳定配对的输入。

```sh
python -B bounds.py examples/two-cycles.json
python -B repair.py solve examples/two-cycles.json > /tmp/p04-methods-upper.json
python -B repair.py verify examples/two-cycles.json /tmp/p04-methods-upper.json --optimal
```

本次受审版本的 SHA-256 如下。

```text
c28d3e57ea82a9c0c22b133341e43f15be8c3bb3c9b73f1d6bd3873c562e7824  bounds.py
96f07ae2e72b9dd22595e8eb90cd4c80f60dccb2a06cebe4d75907dbe4eff8bc  repair.py
1b64c4eb49d9f04a9a936037c93e75c33339795f905601dcb78ad11d6bf90a93  examples/two-cycles.json
0f7123d0118460955ef5570860658c6e48438c3099196839c96f7a4742339153  evidence/two-cycles-bound.json
05d88f7e5f866d059787016f6ce3805da37c15cf3a676068fed73ebb73397af3  README.md
```

<details><summary>独立探针与原始输出</summary>

将下段保存为临时文件，在项目目录执行 `PYTHONPATH=. python -B /path/to/probe.py`。

```python
import json
from itertools import combinations
from collections import Counter
from random import Random
from bounds import lower_bound
from repair import solve

def pairings(names):
    if not names:
        yield ()
        return
    last = names[-1]
    for i in range(len(names)-1):
        for rest in pairings(names[:i]+names[i+1:-1]):
            yield rest + ((last, names[i]),)

def stable(p, match):
    mate = {k:v for a,b in match for k,v in ((a,b),(b,a))}
    return not any(b != mate[a] and p[a].index(b)<p[a].index(mate[a]) and p[b].index(a)<p[b].index(mate[b]) for a,b in combinations(p,2))

def is_stable(p, ms):
    edges = tuple(combinations(p,2))
    rankings = {x: {y:i for i,y in enumerate(p[x])} for x in p}
    for mate in ms:
        if not any(b!=mate[a] and rankings[a][b]<rankings[a][mate[a]] and rankings[b][a]<rankings[b][mate[b]] for a,b in edges):
            return True
    return False

def neighbors(p):
    for name,row in p.items():
        for i in range(len(row)-1):
            q={k:list(v) for k,v in p.items()}
            q[name][i],q[name][i+1]=q[name][i+1],q[name][i]
            yield q

def check_two(p):
    ms = [{k:v for a,b in pairs for k,v in ((a,b),(b,a))} for pairs in pairings(tuple(p))]
    assert not is_stable(p,ms)
    ns=list(neighbors(p))
    assert not any(is_stable(q,ms) for q in ns)
    cert=solve(p)
    q={k:list(v) for k,v in p.items()}
    for step in cert['swaps']:
        row=q[step['person']]; i=row.index(step['left'])
        assert row[i+1] == step['right']
        row[i],row[i+1]=row[i+1],row[i]
    assert len(cert['swaps'])==2 and stable(q,cert['matching'])
    return len(ns),len(ms)

p=json.load(open('examples/two-cycles.json'))
whole=tuple(p)
assert not any(stable(p,m) for m in pairings(whole))
blocks=lower_bound(p)
assert len(blocks)==2 and set(blocks[0]).isdisjoint(blocks[1])
counts=Counter(len(lower_bound(q)) for q in neighbors(p))
print('original neighboring bounds',dict(sorted(counts.items())))
for name in p:
    q={k:list(v) for k,v in p.items()}
    q[name][2],q[name][3]=q[name][3],q[name][2]
    if len(lower_bound(q)) != 1: continue
    try: shape=check_two(q)
    except AssertionError: continue
    print('loose after swap',name,q[name], 'bound 1, true 2',shape)
    break
else:
    raise AssertionError('expected loose case')
rng=Random(92017)
external=('I','J')
ten={}
for name,row in p.items():
    others=row[3:]+list(external)
    rng.shuffle(others)
    ten[name]=row[:3]+others
for e in external:
    others=list(p);rng.shuffle(others)
    ten[e]=others+[x for x in external if x!=e]
blocks=lower_bound(ten)
assert len(blocks)==2 and set(blocks[0]).isdisjoint(blocks[1])
print('ten participants',blocks,'bound 2, true 2',check_two(ten))
```

```text
original neighboring bounds {1: 20, 2: 28}
loose after swap A ['B', 'C', 'E', 'D', 'F', 'G', 'H'] bound 1, true 2 (48, 105)
ten participants [('A', 'B', 'C', 'D'), ('E', 'F', 'G', 'H')] bound 2, true 2 (80, 945)
```

</details>
