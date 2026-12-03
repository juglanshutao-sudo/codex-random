# P01 回转称量台 · 方法与实现独立审查

审查者 `/root/research_method`，于 2026-12-03 使用同一云机独立重建基线和附加探针。审查者未实现或修改项目代码。本记录绑定下列V3源码与数据。环境为 Linux、CPython 3.12.14。 独立矩阵参照使用 SymPy 1.14.0。

**结论：在声明范围内获得支持。** 独立研究结论针对已标定饱和输出的有限、互不作用继电元。对固定训练表逐场强取均值的无记忆基线只访问训练读数。逐步真值用于打分，模型用观测尾和与反向阈值接触历史预测。两个误差只在共同可打分时刻取最大值，并另报模型覆盖率。完整例里同一场强 3 的留出真实值最小 −4、最大 10，任何仅依赖当前场强的单值预测，其该组最大误差至少为 7，文中基线实得 7。留出用新驱动历史，部分起始步与训练序列重合。合成真值生成器与模型都采用同一继电元物理规则，结果不衡量真实材料的模型失配。

**默认线性反演。** 自建四级非等距网格，保留或删除五个有效尾和的每一种组合，共 32 种。用独立观测矩阵的零空间判断每个权重与每个历史输出能否由饱和值和观测唯一确定。192 个单元和 6,144 个留出时刻的值及可确定性全部吻合，基线也逐点等于相同观测按场强分组的均值。原例删去 (1,3) 后，缺点的磁化观测可在原始值上增加 2，四个受影响质量就从 (2,1,0,2) 变为 (1,2,1,1)。两组质量均非负，留下的观测相同。

**问题与复验。** 原先遇到缺测即报告未知，读者可能把线性未知推广为引入非负先验后仍不可确定。例如三个格点、饱和值零、无观测，非负质量的唯一可能是全部为零。交批次负责人修正文档解释并复验新增的非负区间模式。V3 的 `--nonnegative` 对该例给出每格和路径的 [0,0]；多个缺点且正饱和值时按文档报告超出一维求解范围。对每一个单缺点位置，自建 15 份零或非负质量档案，以质量为未知量分别令其一为零，求解观测等式的方阵，保留可行端点，再从端点对全部目标直接取最小和最大。75 例、450 个单元区间、2,400 个路径区间全匹配。此问题已关闭。

**复现命令及原始结果。** 在项目目录运行下列命令。前者等同保存的 V3 示例，四组 V1 原始 JSON 和汇总也逐字节相同。

```sh
python -B ledger.py examples/one-hole.json --nonnegative > /tmp/one-hole-replay.json
cmp /tmp/one-hole-replay.json evidence/v3/one-hole.json
python -B campaign.py /tmp/ledger-methods-replay
diff -qr evidence/v1 /tmp/ledger-methods-replay
```

## 受审文件 SHA-256

```text
f6f74edd7b1865915d5a4a6f455baa96d4c971c5b9fe0e5cb80f4eb1619b84c3  ledger.py
0d43bfea8d71ad257c1e800b30cf2b20f2fb5da8a9e83edc845ee6381c7aaf0f  campaign.py
e2d355f47542810a11abaad440f3c1c030d56504f5d2cf47a8373e4d03419c94  examples/one-hole.json
74d891840a37577eb9f1ca37b2a29a5c8dcf12aa2f70b417ad0f8bcd62aeaafc  evidence/v1/summary.json
b8e29b95469175c83e039225fc6f4171b784f708cb8879df950d9fd6bd42f97d  evidence/v3/one-hole.json
```

## 附加探针

以下各段可分别保存为临时 Python 文件，在项目根目录用 `PYTHONPATH=. python -B /path/to/probe.py` 运行。原始输出中的比较均由断言执行。

<details><summary>核验程序1</summary>

```python
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations,product
from sympy import Matrix
from ledger import analyze
G=[-8,-1,7,30]
C=list(combinations(G,2))
W=[1,3,2,5,4,7]
S=sum(W)
observations=[(r,h) for r in G for h in G if r<=h and h not in (G[-1],G[0])]
def row(r,h):
    return [int(l>=r and u>h) for l,u in C]
def dot(v,w):
    return sum(i*j for i,j in zip(v,w))
def negatives(drive):
    selected=[False]*len(C)
    for v in drive:
        for i,(lo,hi) in enumerate(C):
            if v<=lo: selected[i]=True
            if v>=hi: selected[i]=False
    return list(map(int,selected))
drives=[list(d) for d in product(G,repeat=3)]
counts=Counter()
for bitmap in range(1<<len(observations)):
    pts=[z for i,z in enumerate(observations) if bitmap&(1<<i)]
    obs=[[r,h,S-2*dot(row(r,h),W)] for r,h in pts]
    kernel=Matrix([[1]*len(C)]+[row(r,h) for r,h in pts]).nullspace()
    result=analyze(dict(grid=G,saturation=S,observations=obs,paths={str(i):d for i,d in enumerate(drives)}))
    def known(v): return all(dot(v,h)==0 for h in kernel)
    for i,item in enumerate(result['cells']):
        expected=W[i] if known([int(i==j) for j in range(len(C))]) else None
        assert item['estimate']==expected
        counts['cells']+=1
    for item in result['steps']:
        drive=drives[int(item['path'])][:item['step']+1]
        v=negatives(drive)
        mean=[y for r,h,y in obs if h==drive[-1]]
        exp=S-2*dot(v,W) if known(v) else None
        bas=Q(sum(mean),len(mean)) if mean else None
        assert item['predicted']==exp
        assert (Q(item['baseline']) if item['baseline'] is not None else None)==bas
        counts['steps']+=1
    counts['masks']+=1
print(dict(counts))
zero=analyze(dict(grid=[0,1,2],saturation=0,observations=[],paths={'a':[1]}))
print('zero-saturation nonnegative mass example', [c['estimate'] for c in zero['cells']],zero['steps'][0]['predicted'])
```

</details>

<details><summary>核验程序2</summary>

```python
from fractions import Fraction as F
from itertools import combinations,product
from random import Random
from collections import Counter
from sympy import Matrix
from ledger import analyze
rng=Random(445); counts=Counter()
grid=[-7,0,2,18]; cells=list(combinations(grid,2))
probes=[(r,h) for r in grid for h in grid if r<=h and h not in (grid[0],grid[-1])]
def row(obs):return [int(lo>=obs[0] and hi>obs[1]) for lo,hi in cells]
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def neg(path):
    flags=[False]*len(cells)
    for x in path:
        for i,(lo,hi) in enumerate(cells):
            if x<=lo: flags[i]=True
            if x>=hi: flags[i]=False
    return list(map(int, flags))
for missing in probes:
    kept=[o for o in probes if o!=missing]
    A=Matrix([[1]*6]+[row(o) for o in kept])
    inverses=[]
    for j in range(6):
        D=A.col_join(Matrix([[int(i==j) for i in range(6)]]))
        if D.det(): inverses.append(D.inv())
    for trial in range(15):
        w=[rng.randrange(4) for i in range(6)] if trial else [0]*6
        sat=sum(w); tails=[dot(row(o),w) for o in kept]
        Y=Matrix([sat]+tails+[0])
        vertices=[p for inv in inverses if min(p:=inv*Y)>=0]
        assert vertices
        drives={str(i):list(v) for i,v in enumerate(product(grid,repeat=2))}
        result=analyze(dict(grid=grid,saturation=sat,observations=[[r,h,sat-2*z] for (r,h),z in zip(kept,tails)],paths=drives),True)
        for i,c in enumerate(result['cells']):
            assert list(map(F,c['nonnegative_range']))==[min(v[i] for v in vertices),max(v[i] for v in vertices)]
            counts['cell_ranges']+=1
        for s in result['steps']:
            v=neg(drives[s['path']][:s['step']+1])
            ys=[sat-2*dot(v,p) for p in vertices]
            assert list(map(F,s['nonnegative_range']))==[min(ys),max(ys)]
            counts['step_ranges']+=1
        counts['cases']+=1
zero=analyze(dict(grid=[0,1,2],saturation=0,observations=[],paths={'a':[1]}),True)
assert zero['nonnegative_envelope']['status']=='zero_saturation'
assert all(c['nonnegative_range']==[0,0] for c in zero['cells']+zero['steps'])
print(dict(counts),'zero_saturation all exact')
```

</details>

```text
{'cells': 192, 'steps': 6144, 'masks': 32}
{'cell_ranges': 450, 'step_ranges': 2400, 'cases': 75} zero_saturation all exact
```
