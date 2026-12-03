# P01 独立复现、反例与跨条件检验

**题目**　正向洗牌的三种观测

作者为 /root/p01，独立评审为 /root/replicate。评审未参与实现或读取另两项评审意见。基线提交为 `271605ea1505f4102597da5de1ffa6039adf0300`，本次核验仅限 `riffle-projection--cee797--p01` 目录。验收目标取自项目 brief.json 的 hypothesis、baseline、test 与 README 的实际结论。核查范围为 riffle.py、examples/RRBB.json、examples/RRRBBB.json、evidence/six-card-sweep.tsv、evidence/rule-reversal.tsv。

**验收结论：通过。** 四张牌的反转和六张牌的先后达标均能用物理交错法复现。按每个可能的切点枚举左包所占位置，反复对实际牌序卷积；预言机的转移不使用升段公式。再对所有等概率排列独立投影构造均匀参照。冻结的 20 个六牌起始牌序乘 7 轮乘 4 层共 560 个总变差全部相等。轮流分发早达标 16 个、同步 4 个。RRRBBB 的标号、色串、块发、轮发首次达标分别是第 5、3、3、2 轮。四张牌、阈值 1/5：RRBB 第一轮块发/轮发为 13/48、5/48，改为 RBRB 则是 1/6、5/24。

**压力与适用范围。** 另取 ABACB、目标色 B、三人、0–4 轮、阈值 0。在不等手数情形，第四轮块发总变差 597/16384，轮发 3441/327680。四层阈值均未达到。两个冻结 JSON 和这份新增 JSON 一共核对 6,288 个逐轮标号或投影结果的质量。标号等价类按排列展开再比较。参照为逐包物理机制的有限精确测度，本次独立穷举最高六张牌；未测九张全异牌的资源边界。未发现影响此结论的缺陷，无修改要求。

**实跑命令。** 在临时目录设置 SRC 为冻结项目绝对路径。运行以下两条，返回码均为 0。

```sh
export SRC=/tmp/ember-audits/271605ea1505f4102597da5de1ffa6039adf0300/riffle-projection--cee797--p01
python3 -B "$SRC/riffle.py" --deck ABACB --focus B --hands 3 --rounds 4 --tolerance 0 --json uneven.json
python3 -B p01.py
```

## 可保存为 p01.py 的独立复验程序

程序只读取冻结数据，在运行时的临时工作目录中产生另选输入的文件。复验新提交时将 SRC 指向该版本的项目目录。

```python
import csv,json
from collections import Counter
from itertools import permutations,combinations
from pathlib import Path
from fractions import Fraction as F
from functools import cache
from math import factorial
import os
root=Path(os.environ['SRC'])
@cache
def chain(n,k):
    start=tuple(range(n)); cur=Counter({start:1}); result=[cur]
    # For a specified cut m enumerate the output slots occupied by the left packet.
    ops=[]
    for m in range(n+1):
        for slots in combinations(range(n),m):
            left=iter(start[:m]);right=iter(start[m:])
            ops.append(tuple(next(left) if j in slots else next(right) for j in start))
    for i in range(k):
        dst=Counter()
        for order,w in cur.items():
            for op in ops: dst[tuple(order[j] for j in op)]+=w
        cur=dst; result.append(cur)
    return result
def tables(deck,focus,hands,k):
    o=list(permutations(range(len(deck)))); uniform=len(o)
    size,extras=divmod(len(deck),hands)
    blocks=[i for i in range(hands) for _ in range(size+(i<extras))]
    def keys(p):
        word=''.join(deck[j] for j in p)
        return [p,word,','.join(str(sum(x==focus for x,seat in zip(word,blocks) if seat==j)) for j in range(hands)),','.join(str(word[j::hands].count(focus)) for j in range(hands))]
    keyset=list(zip(*map(keys,o))); ans=[]
    for pm in chain(len(deck),k):
        row=[]
        for ks in keyset:
            ref=Counter(ks);mass=Counter()
            for key,p in zip(ks,o):mass[key]+=pm[p]
            div=sum(pm.values())
            row.append((F(sum(abs(mass[key]*uniform-ref[key]*div) for key in ref),2*uniform*div),mass,ref))
        ans.append(row)
    return ans
with open(root/'evidence/six-card-sweep.tsv') as f: sweeps=list(csv.DictReader(f,delimiter='\t'))
wins=Counter()
for deck in sorted({r['deck'] for r in sweeps}):
    data=tables(deck,'R',2,6)
    first=[next(i for i,row in enumerate(data) if row[j][0]<=F(1,10)) for j in range(4)]
    wins['round sooner' if first[3]<first[2] else 'tie' if first[3]==first[2] else 'block sooner']+=1
    for r in (v for v in sweeps if v['deck']==deck):
        assert [F(r[x]) for x in ('labeled_tv','color_tv','block_tv','round_tv')]==[z[0] for z in data[int(r['k'])]]
        assert [int(r[x]) for x in ('first_block','first_round')]==first[2:]
print('six card x four layers:',len(sweeps)*4,wins)
all_masses=0
for f in [root/'examples/RRRBBB.json',root/'examples/RRBB.json',Path('uneven.json')]:
    j=json.loads(f.read_text()); data=tables(j['deck'],j['focus'],j['players'],len(j['rounds'])-1)
    for group,layerdata in zip(j['rounds'],data):
        for layer,(tv,mass,ref) in zip(('labeled','colors','hands_block','hands_round'),layerdata):
            obj=group['layers'][layer]
            assert F(obj['tv'])==tv
            if layer=='labeled':
                rows={int(r['outcome'].split('=')[-1]):r for r in obj['masses']}; bins=Counter()
                for p,w in mass.items():
                    d=sum(p.index(i)>p.index(i+1) for i in range(len(p)-1));bins[d]+=1
                    assert rows[d]['shuffle_weight']==w and rows[d]['uniform_fibers']==1
                assert bins=={d:r['multiplicity'] for d,r in rows.items()}
            else:
                assert set(mass)=={r['outcome'] for r in obj['masses']}
                assert all(mass[r['outcome']]==r['shuffle_weight'] and ref[r['outcome']]==r['uniform_fibers'] for r in obj['masses'])
            all_masses+=len(mass)
    print(j['deck'],j['first_at_or_below'])
print('individual masses verified',all_masses)
with open(root/'evidence/rule-reversal.tsv') as f:
    records=list(csv.DictReader(f,delimiter='\t'))
for deck in ('RRBB','RBRB'):
    run=tables(deck,'R',2,4)
    for entry in (row for row in records if row['deck']==deck):
        for i,rule in ((2,'block'),(3,'round')):
            assert F(entry[rule+'_tv'])==run[int(entry['k'])][i][0]
            assert int(entry['first_'+rule])==next(k for k,v in enumerate(run) if v[i][0]<=F(1,5))
    print(deck,'one-round block / round',run[1][2][0],run[1][3][0])
```
