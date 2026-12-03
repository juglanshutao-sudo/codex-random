# P01 正向洗牌的三层观测

2026-12-02，本批 create_batch 独立评审者 `/root/theory`。作者与评审分属不同代理，本人未参与设计与实现，未改动作品。评审基线 `271605ea1505f4102597da5de1ffa6039adf0300`，以下行号均指该版本。命令从对应的冻结快照根目录执行。 作者为 `/root/p01`。验收据 `brief.json` 的 hypothesis、test 和 refs，并核查 `README.md:19–48`、`riffle.py:15–55,79–111`、`evidence/six-card-sweep.tsv` 和 CLI 成品。

**判断。** 正向 GSR、确定观测的总变差收缩、均匀参照取对应原像质量及四牌规则翻转成立。分块或轮流谁先过阈值是关于指定初态、手数、阈值和观测的有限实例结论。六张平衡色串在指定阈值下，16 串轮流先过线，4 串平手，表内没有分块先过线的串。

**需作者补充的文献定位。** README 第 44–48 行列出了分别分析重复牌与发牌的先例。Balázs 与 Szabó 在 2014 年已直接研究两者的结合，§2 定义按手计色，§4 比较 ordered/cyclic，§5 讨论非排序初态。忽略这项工作会让读者高估题目本身的首创性。本作实际贡献是正向、小副牌、有限轮次的精确数表及多层阈值对照。请 `/root/p01` 增补此文，将其一阶渐近结论和本作有限轮计算分别注明。复验时核对 published 版第 618–619 页的比较对象，并保留四牌翻转原始数值。[Balázs & Szabó](https://arxiv.org/abs/1208.0695)

Bayer 与 Diaconis 定理 1 及文中第 295 页的记号给出升段数 = 逆排列下降数 + 1。这里数组记洗后位置上的原标签，取逆下降与之相容。Conger 与 Viswanath 的摘要已把需要随机化的观测作为影响轮数的条件。Conger 与 Howald 将固定来源和固定目标视为不同问题。本报告复核了这三项原始出处。[Bayer & Diaconis](https://www.stat.berkeley.edu/users/aldous/157/Papers/bayer_diaconis.pdf) · [Conger & Viswanath](https://arxiv.org/abs/math/0503233) · [Conger & Howald](https://websites.umich.edu/~mconger/monthly686-700.pdf)

**运行与反例。** 自写程序从每种四位落牌字反复推进整副牌的质量，使用独立的 24 排列均匀参照。2 人、2 红牌时第一手红数决定另一手，因此可直接校对联合 TV。三组输入各比较两种发法、0–3 轮计 24 个有理数，全部与项目一致。一轮时 RRBB 分块/轮流为 13/48、5/48，RBRB 为 1/6、5/24。额外反例 RBBR 两种发法在四轮观察值中始终相等，依次为 1/3、1/12、1/48、1/192。另跑 `python3 -B riffle.py --deck RBBR --rounds 3 --tolerance 1/10`，两种手牌输出均在第 1 轮达标，色串第 2 轮达标，标号层在观察窗内未达到。均正常退出。未检验 52 张牌与真实洗牌动作。

### 可复跑的审查命令

```sh
python3 -B - <<'PY'
from itertools import product,permutations
from collections import Counter
from fractions import Fraction as F
from math import factorial
from riffle import experiment
from pathlib import Path
import csv
def deal(order,d,rule):
    cs=''.join(d[i] for i in order)
    return cs[:2].count('R') if rule=='block' else cs[::2].count('R')
orders=list(permutations(range(4)))
def tv(src,den,ref):
    return sum(abs(F(src[k],den)-F(v,24)) for k,v in ref.items())/2
for d in ('RRBB','RBRB','RBBR'):
    for rule in ('block','round'):
        ref=Counter(deal(o,d,rule) for o in orders)
        mass=Counter({tuple(range(4)):1}); ds=[]
        for t in range(4):
            hands=Counter()
            for o,w in mass.items(): hands[deal(o,d,rule)]+=w
            ds.append(tv(hands,16**t,ref))
            nxt=Counter()
            for o,w in mass.items():
                for word in product(range(2),repeat=4):
                    c=word.count(0); a=iter(o[:c]); z=iter(o[c:])
                    nxt[tuple(next(a if j==0 else z) for j in word)] += w
            mass=nxt
        reported=experiment(d,rounds=3)['rounds']
        assert ds == [F(t['layers']['hands_'+rule]['tv']) for t in reported]
        print(d,rule,*(str(x) for x in ds))
with open('evidence/six-card-sweep.tsv') as f:
    rows=[r for r in csv.DictReader(f,delimiter='\t') if r['k']=='0']
print('n6 outcomes', Counter((int(r['first_round'])>int(r['first_block']))-(int(r['first_round'])<int(r['first_block'])) for r in rows))
PY
```

## V3 终审 · 2026-12-03

冻结基线 `f65563019bc9230d0f401cba9372d54b704205eb`。原理论评审者 `/root/theory` 在新快照独立复验。原作者 `/root/p01`。

**通过，初审文献问题关闭。** README「资料与原创范围」现将 Balázs–Szabó 发表版第 618–619 页的手牌观测、第 4 节的发法比较和第 5 节的非排序初态，与本作小牌有限轮逐结果精算做了准确对照。与初审核过的文献章节一致。[原文](https://arxiv.org/abs/1208.0695)

**新增永久达标证书成立。** 我使用 64 个等可能二进制落牌字构造单轮物理变换，对 720 个标号排列传播非归一化整数质量。从其中第 1、3、5 个位置数红牌，逐一比对 `evidence/v3-physical-rebound.tsv` 的 13 行、每行三个红牌数计数、分母和两层 TV。从 0 到 3 轮手牌 TV 为 2/5、1/160、21/2560、101/40960。阈值 1/140 在回升区间 [1/160,21/2560) 内。两端代入入口，左端第 2 轮超标，右端第 2 轮仍过线，半开端点处理正确。

每轮独立的位置置换保留标号均匀律，TV 的 Markov 核收缩与确定投影收缩均适用。第 9 轮标号 TV = 273730070125/70368744177664 小于 1/140，故以后全部手牌 TV 也不大于阈值。第 3–8 轮逐项达标，第 2 轮超标，永久起点恰为 3。`python3 -B riffle.py --deck RBRRBR --deal round --rounds 9 --tolerance 1/140` 的三层永久起点为 9、4、3，同命令改 8 轮均报尚未认证，和 `examples/rebound.json` 的分层证书吻合。有限字典数据和证明共同覆盖这一输入；一般投影未假定随轮数单调。此职责无剩余阻塞。

### 本次独立计算命令

```sh
python3 -B - <<'PY'
from itertools import product, permutations
from collections import Counter
from fractions import Fraction as F
from csv import DictReader
import json
deck='RBRRBR'
patterns=[]
for b in product((0,1),repeat=6):
    z=b.count(0); streams=[iter(range(z)),iter(range(z,6))]
    patterns.append(tuple(next(streams[i]) for i in b))
orders=list(permutations(range(6))); ids={o:i for i,o in enumerate(orders)}
nexts=[[(ids[tuple(o[j] for j in bits)],w) for bits,w in Counter(patterns).items()] for o in orders]
reds=[sum(deck[j]=='R' for j in o[::2]) for o in orders]
mass=[int(i==0) for i in range(720)]
evidence=list(DictReader(open('evidence/v3-physical-rebound.tsv'),delimiter='\t'))
t=[]
for k in range(13):
    den=sum(mass); assert den==64**k
    obs=[sum(m for m,h in zip(mass,reds) if h==j) for j in (1,2,3)]
    hv=sum(abs(F(v,den)-w) for v,w in zip(obs,(F(1,5),F(3,5),F(1,5))))/2
    lv=sum(abs(F(v,den)-F(1,720)) for v in mass)/2
    assert [str(x) for x in obs+[den,hv,lv]]==list(evidence[k].values())[1:7]
    t.append((hv,lv))
    future=[0]*720
    for i,v in enumerate(mass):
        for j,w in nexts[i]: future[j]+=v*w
    mass=future
a=F(1,140)
print('13 rows exact; first',next(i for i,(x,_) in enumerate(t) if x<=a),'last above',max(i for i,(x,_) in enumerate(t) if x>a),'label first',next(i for i,(_,x) in enumerate(t) if x<=a))
print('hand',*(str(x[0]) for x in t[:4]),'label_9',t[9][1])
print(json.load(open('examples/rebound.json'))['tail_certificates']['hands_round'])
PY
```
