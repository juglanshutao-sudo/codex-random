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

## V3 终审追加

冻结提交 `f65563019bc9230d0f401cba9372d54b704205eb`。原作者与评审身份同上。以下复核针对本版的算法、运行入口和实际导出。

**复核通过，回升与有限窗口的区分已关闭。** 实跑新的 CLI 并逐字段对比 rebound.json。用物理左右包交错卷积至第 12 轮，对照 v3-physical-rebound.tsv 的 13 行，逐项比较手牌质量与标号、手牌两项总变差。RBRRBR 的手牌总变差从第 1 轮的 1/160 上升到第 2 轮的 21/2560。对容限 1/140、1/160、21/2560、0、1 和六种窗口终点组成的 30 个条件，我从独立质量序列先求穿越、反弹和当前连续达标起点，再读取实际导出比较。闭开阈值的两个边界亦吻合。

容限 1/140 时，第 8 轮仍缺永久证书，第 9 轮的标号距离 273730070125/70368744177664 已低于容限。由于同一随机转移保持标号均匀分布且总变差收缩，此后所有投影均有同一上界。结合已穷举的第 3 至 8 轮，永久起点可定位为 3。全红常数投影在容限为零且仅看第 0 轮也得到合法永久证书。结论限于重复独立 GSR。没有剩余复现阻塞。

在新建临时目录中，将下列程序保存为 check-v3.py 后，用同一冻结快照复跑。

```sh
export SRC=/tmp/ember-audits/f65563019bc9230d0f401cba9372d54b704205eb/riffle-projection--cee797--p01
python3 -B check-v3.py
```

```python
from pathlib import Path
import os, subprocess, json, csv
from fractions import Fraction as F
from itertools import permutations,combinations
from collections import Counter
src=Path(os.environ['SRC'])
base=tuple(range(6)); permutations6=list(permutations(base)); ops=[]
for l in range(7):
    for left in combinations(base,l):
        lp=iter(base[:l]);rp=iter(base[l:])
        ops.append(tuple(next(lp) if i in left else next(rp) for i in base))
cur={base:1}; data=list(csv.DictReader((src/'evidence/v3-physical-rebound.tsv').open(),delimiter='\t'))
for k,row in enumerate(data):
    assert int(row['k'])==k
    weight=Counter()
    for ordering,w in cur.items():weight[sum('RBRRBR'[i]=='R' for i in ordering[::2])]+=w
    assert [weight[j] for j in (1,2,3)]==[int(row[f'weight_{j}red']) for j in (1,2,3)]
    den=64**k; ref=Counter(sum('RBRRBR'[i]=='R' for i in p[::2]) for p in permutations6)
    hand=sum(abs(F(weight[j],den)-F(ref[j],720)) for j in ref)/2
    full=sum(abs(F(cur.get(p,0),den)-F(1,720)) for p in permutations6)/2
    assert (hand,full)==(F(row['hand_tv']),F(row['labeled_tv']))
    nxt=Counter()
    for p,w in cur.items():
        for op in ops:nxt[tuple(p[i] for i in op)]+=w
    cur=nxt
def cli(deck,k,t):
    subprocess.run(['python3','-B',src/'riffle.py','--deck',deck,'--rounds',str(k),'--deal','round','--tolerance',str(t),'--json','p01-out.json'],stdout=subprocess.DEVNULL,check=True)
    return json.load(open('p01-out.json'))
truth=json.loads((src/'examples/rebound.json').read_text())
assert cli('RBRRBR',9,'1/140')==truth
for threshold in map(F,('1/140','1/160','21/2560','0','1')):
    for horizon in (0,1,2,8,9,12):
        obj=cli('RBRRBR',horizon,threshold)
        rows=data[:horizon+1]; ins=[F(r['hand_tv'])<=threshold for r in rows]
        hit=next((k for k,b in enumerate(ins) if b),None)
        fail=next((k for k in range(hit or 0,len(ins)) if hit is not None and not ins[k]),None)
        expected=(max([k for k,v in enumerate(ins) if not v],default=-1)+1 if ins[-1] else None)
        assert (obj['first_at_or_below']['hands_round'],obj['first_above_after_crossing']['hands_round'],obj['in_range_since']['hands_round'])==(hit,fail,expected)
        cert=obj['tail_certificates']['hands_round'];at=next((k for k,r in enumerate(rows) if F(r['labeled_tv'])<=threshold),None)
        assert (cert is None) if at is None else (cert['verified_at']==at and cert['permanent_from']==expected)
print('13 exact physical rows; 30 threshold/horizon combinations; permanent',truth['tail_certificates']['hands_round'])
assert cli('RRRR',0,'0')['tail_certificates']['hands_round']['permanent_from']==0
```
