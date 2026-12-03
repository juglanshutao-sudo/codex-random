# P03 相同请求边际下的自组织表成本

2026-12-02，本批 create_batch 独立评审者 `/root/theory`。作者与评审分属不同代理，本人未参与设计与实现，未改动作品。评审基线 `271605ea1505f4102597da5de1ffa6039adf0300`，以下行号均指该版本。命令从对应的冻结快照根目录执行。 作者为 `/root/p03`。据 `brief.json` 的 hypothesis、test、refs 核验，检查 `README.md:19–63`、`model.py:29–111`、`demo/principal/summary.csv` 和实际成图 `demo/principal/cost-gap.png`。图中实线、虚线和模拟点分别给出了有限、稳态和配对结果，有限曲线在约 20% 处越过零。

**判断。** 当首请求取自 p 时，转移矩阵 ρI+(1−ρ)1p 逐时保持边际。有限时域中瞬时成本与各步平均成本有别。连续多项式在相邻异号点之间必有零点，二分能定位其中一个。图与文字未声称全域只有这一个交点。对于 ρ=1，轨迹只包含首个抽中元素，此时任意长期平均成本均为 1。不同 ρ 的固定有限样本并不必然有相同直方图。

**需作者修订的参照差距。** README 第 59–63 行写出 Rivest 的独立基准及 Coffman–Jelenković 的相关 MTF 背景。但第一个原文图 1、式 (10) 周围已经使用本作一模一样的 (.6,.3,.1)，并给出长期成本约 1.67 与 1.72。Lam、Leung、Siu 1984 更直接地研究马尔可夫输入下两条规则，摘要明确说明数值比较 transpose 与 MTF。请 `/root/p03` 标明相同权重的原始对照，补入该近邻，明确固定初态、有限 60 步、给定持续过程下的交点及原始重放是这次验证的内容。复验要求独立态稳态数与下列精确分数吻合，且有限时域与原文的长期结论分开。Coffman–Jelenković 的研究对象与现有 README 所述相符。[Rivest](https://people.csail.mit.edu/rivest/pubs/Riv76a.pdf) · [Lam、Leung、Siu](https://www.cambridge.org/core/journals/journal-of-applied-probability/article/abs/self-organizing-files-with-dependent-accesses/94698A4ECCA3B54746F9A7DC14016280) · [Coffman & Jelenković](https://www.cs.columbia.edu/~coffman/webpapers/mymtf6.pdf)

**运行与反例。** 嵌入到重新抽样时刻，MTF 只在这些时刻可能改变顺序，复制上次命中取首位成本 1。独立刷新下，两元素 i,j 最后一次命中为 j 的概率为 pⱼ/(pᵢ+pⱼ)，可得 MTF 稳态期望 1+Σᵢ<ⱼ2pᵢpⱼ/(pᵢ+pⱼ)。所以本组权重在 ρ<1 下为 1+(1−ρ)101/140，ρ=1 由锁定情形也给 1。实际逐分数对比六个参数全数相同。独立态为 MTF=241/140、transpose=67/40，ρ=1/2 为 381/280 与 377/270。另用完全相同的经验计数 (2,1,1) 逐步重放，从 (0,1,2) 排列开始，轨迹 (0,2,0,1) 的总成本 MTF/transpose=9/8，而 (1,2,0,0) 为 9/10。这是有限路径上只知道频率不能判优的具体反例。运行 `python3 -B verify.py`，7 项全部通过。

### 可复跑的审查命令

```sh
python3 -B - <<'PY'
from itertools import permutations
from fractions import Fraction as F
from model import finite
from csv import DictReader
p=tuple(map(F,('3/5','3/10','1/10')))
iid=1+sum(2*x*y/(x+y) for i,x in enumerate(p) for y in p[i+1:])
for r in (F(0),F(1,4),F(1,2),F(3,4),F(9,10),F(1)):
    expected=1+(1-r)*(iid-1)
    _,lim=finite((6,3,1),r,(0,1,2),60,True)
    assert expected==lim['mtf']
    print(r,expected,lim['transpose'])
def cost(word,mtf):
    a=[0,1,2]; tot=0
    for x in word:
        i=a.index(x);tot+=i+1
        a.insert(0 if mtf else max(i-1,0),a.pop(i))
    return tot
for length in range(3,10):
    paths=set(permutations(([0,1,2]*(length//3+1))[:length]))
    winners={k:next(((w,cost(w,True),cost(w,False)) for w in sorted(paths) if (cost(w,True)-cost(w,False))*k>0),None) for k in (1,-1)}
    if all(winners.values()): print('matched-counts',length,winners); break
with open('demo/principal/summary.csv') as f: print('stored rho=0',next(DictReader(f))['stationary_transpose'])
PY
```

## V3 终审 · 2026-12-03

冻结基线 `f65563019bc9230d0f401cba9372d54b704205eb`。原理论评审者 `/root/theory` 在新快照独立复验。原作者 `/root/p03`。

**通过，初审文献问题关闭。** README 的文献段落正确标明 Rivest 图 1 和式 (10) 附近使用相同请求权重，区分原文的稳态成本与本作的有限 60 步数值，补入 Lam、Leung、Siu 对依赖访问下两条启发式规则的已有比较。与初审核过的原文一致。[Rivest](https://people.csail.mit.edu/rivest/pubs/Riv76a.pdf) · [Lam、Leung、Siu](https://doi.org/10.2307/3213645)

**V3 的唯一根声明成立。** 我把上一请求、MTF 排列和 transpose 排列作为一个状态，同一步同时更新两张表，从整数转移质量累计总差。该程序自行实现列表移动，不用作者的模型与 Bernstein 函数。对 ρ=j/59，j=0…59，所有精确值与已导出 `demo/principal/bernstein.csv` 的多项式相等；两侧次数均至多 59，因此已确认多项式恒等。前 12 个系数为正，随后 48 个为负，两端各非零。作 u=ρ/(1−ρ) 代换，乘以正因子 (1+u)⁵⁹，Descartes 符号法则给出内部正根总数至多 1，端值异号又保证至少 1。实际在 51/256 和 205/1024 计算的符号分别为正、负，数值约 +0.000044327 和 −0.000133855。证书只对主例断言唯一；多次变号报告上界和奇偶性符合数学约束。

`python3 -B verify_certificate.py` 的 4 项测试均通过。V2 罕见输入表 `demo/rare/summary.csv` 保留观测标准误 0 且将正态近似区间留空。取权重 (9998,1,1)、ρ=1、T=3，只有首次抽到末位元素才产生平均差 −1/3，故真均差为 −1/30000，处于导出有界区间 [−0.1600537986,+0.1600537986]。界的范围 2(n−1)(T−1)/T 来自共同初态与单步成本上限，独立复本可逐参数应用 Hoeffding。此职责无剩余阻塞。

### 本次独立计算命令

```sh
python3 -B - <<'PY'
from collections import Counter
from fractions import Fraction as F
from math import comb
from csv import DictReader
from itertools import permutations
def move(a,x,mtf):
    i=a.index(x); target=0 if mtf else max(0,i-1)
    s=list(a); s.insert(target,s.pop(i)); return tuple(s),i+1
def state(previous,mt,tt,x):
    u,c=move(mt,x,True); v,d=move(tt,x,False);return (x,u,v),c-d
edges={}
for a in permutations(range(3)):
    for b in permutations(range(3)):
        for j in range(3): edges[j,a,b]=[state(j,a,b,x) for x in range(3)]
ws=(6,3,1); start=(0,1,2)
def independent(r):
    num,den=r.numerator,r.denominator; scale=10*den
    mass=Counter()
    for x,w in enumerate(ws): mass[state(None,start,start,x)[0]]=w
    reward=0
    for _ in range(59):
        reward*=scale; future=Counter()
        for st,m in mass.items():
            for x,(s,gap) in enumerate(edges[st]):
                w=m*((den-num)*ws[x]+(num*10 if st[0]==x else 0))
                future[s]+=w;reward+=w*gap
        mass=future
    return F(reward,60*10*scale**59)
rr=list(DictReader(open('demo/principal/bernstein.csv'))); cs=[F(x['gap']) for x in rr]
def bern(r):
    return sum(comb(59,i)*c*r**i*(1-r)**(59-i) for i,c in enumerate(cs))
for j in range(60):
    r=F(j,59); assert bern(r)==independent(r)
assert all(c>0 for c in cs[:12]) and all(c<0 for c in cs[12:])
print('identical at',60,'points; endpoint signs',cs[0]>0,cs[-1]<0)
for r in (F(51,256),F(205,1024)): print(r,float(independent(r)))
r=next(DictReader(open('demo/rare/summary.csv')))
assert F(-1,30000)>F(r['bounded_ci95_low']) and F(-1,30000)<F(r['bounded_ci95_high'])
print('rare',r['ci_status'],r['bounded_ci95_low'],r['bounded_ci95_high'])
PY
```
