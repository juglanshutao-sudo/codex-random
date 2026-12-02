# P02 独立方法与实现评审

评审任务 `/root/research_methods`，轮次 V1，源代码及归档数据版本 `864d26c6623eff7aba84551ccb30f66187b8d600`。审阅了 `experiment.py`、`report.py`、`configs/study.json`、`tests/test_experiment.py`、README 和 `evidence/study/`。核查使用 Linux、Python 3.12.14 标准库。

**判定**　默认实验的路由、节点守恒与方差计算通过。使用极端但合法的请求份额时，严格排名漏计，需由 P02 修正并独立复验。

**方法**　分别检查了步长为一的序号取模、顺时针模距最小的令牌、HRW 的逐节点最大得分。两个新种子、三套成员、两套令牌数及每组 100 个键产生 3,600 次归属核对，全部相符。对全部 240 个单元、3,840 个逐节点记录，以整数计数和有理数独立恢复总数、两个峰值及 CV²。该模型的键按 ID 固定，更新只替换成员，与重新抽样工作负载是不同实验。连续均匀散列的 CV² 模型在有限令牌数、有限键数下同时计入环分区方差与抽样方差；文档把它用作预测。准入与移除使用同一基线，各有独立的这一点在源码成立。

**发现**　报告先用 float64 计算请求峰值，再用差的符号判断严格排名。种子 11、16 个节点、4,096 个键、每节点 128 个令牌，热点份额为 99999999999999999999/100000000000000000000。HRW 的均匀峰值低于环，二者的最忙节点请求单位却分别为 409499999999999999996178 与 409499999999999999996159。应计一次反转，报告给出 0/1。份额设为 1/2 时，同一条件正确计为 1/1。建议保留峰值整数分子，用其确定顺序与平局，仅在打印数值时格式化。

**复验标准**　上述合法配置须判 1/1，纯热点或精确相等的真实平局须判 0 次反转，原研究配置的八个种子计数保持可复算。

## 实际检查命令与输出

以下命令在上述提交的项目目录运行，输出随后保留。

```bash
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
from itertools import groupby
import csv
from fractions import Fraction
from hashlib import blake2b
import struct
from experiment import Placement, replay
from report import report

def h(domain, seed, key, node=0):
    return int.from_bytes(blake2b(domain+struct.pack('>QQQ',seed,key,node),digest_size=8).digest(),'big')

checks=0
for seed in (456,987):
    for mem in ((1,4,8), (1,4,8,10), (1,8)):
        for v in (1,5):
            ring = Placement('ring',mem,v,seed)
            hrw=Placement('hrw',mem,v,seed)
            modulo=Placement('modulo',mem,v,seed)
            tokens=[(h(b'T',seed,m,j),m) for m in mem for j in range(v)]
            for k in range(100):
                key=h(b'K',seed,k)
                ref=min(tokens,key=lambda t:((t[0]-key)%(1<<64),t[1]))[1]
                assert ring.owner(k)==ref
                assert hrw.owner(k)==min(mem,key=lambda m:(-h(b'H',seed,k,m),m))
                assert modulo.owner(k)==mem[key%len(mem)]
                checks+=3
print('independent ownership checks',checks)
obs=list(csv.DictReader(open('evidence/study/observations.csv')))
nodes=list(csv.DictReader(open('evidence/study/nodes.csv')))
def idx(x):return tuple(x[t] for t in ('case','seed','method','vnodes','event'))
alln={k:list(g) for k,g in groupby(nodes,idx)}
for r in obs:
    ns=alln[idx(r)]
    N,K,T=int(r['nodes']),int(r['keys']),int(r['total_units'])
    keys=[int(x['keys']) for x in ns]; units=[int(x['units']) for x in ns]
    assert (len(ns),sum(keys),sum(units))==(N,K,T)
    assert float(r['demand_peak'])==float(Fraction(N*max(units),T))
    assert float(r['key_peak'])==float(Fraction(N*max(keys),K))
    assert abs(float(r['key_cv2'])-float(Fraction(N*sum(x*x for x in keys),K*K)-1))<1e-14
print('checked study cells',len(obs),'nodes',len(nodes))
for p in ('1/2','99999999999999999999/100000000000000000000'):
    cfg={'seeds':[11],'virtual_nodes':[128],'cases':[dict(name='edge',nodes=16,keys=4096,hot_share=p)]}
    rs,ns=replay(cfg)
    for method in ('hrw','ring'):
        ar=[r for r in ns if r['method']==method and r['event']=='base']
        row=next(r for r in rs if r['method']==method and r['event']=='base')
        print(p,method,row['key_peak'],row['demand_peak'],max(x['units'] for x in ar))
    print(report(cfg,rs).split('Changing the unit')[1].split('seeds.')[0])
PY
```

```text
independent ownership checks 3600
checked study cells 240 nodes 3840
1/2 hrw 1.09765625 8.533333333333333 4368
1/2 ring 1.171875 8.496214896214896 4349
 from keys to requests strictly reversed the ranking on **1/1** 
99999999999999999999/100000000000000000000 hrw 1.09765625 16.0 409499999999999999996178
99999999999999999999/100000000000000000000 ring 1.171875 16.0 409499999999999999996159
 from keys to requests strictly reversed the ranking on **0/1** 
```

## V3 独立复验通过

评审任务 `/root/research_methods`。冻结提交 `da9b2bf9ba58c5511c855b5f01e40237f9d892c0`。复查 `experiment.py`、`report.py`、`capacity.py`、`configs/interior.json`、`tests/test_capacity.py`、归档逐节点和逐条件数据。V1 的严格排名缺陷已关闭。原种子和极端有理数热点份额给出 1/1 反转，份额恰为 1 时正确识别真实平局为 0/1。

我直接在每个节点的整条仿射需求直线上求容量交点，用所有不等式的交集重建可行区间。冻结的 240 个配置全部匹配，包括 120 个无解稀疏配置。标准基础成员集的可行上端中位数为 HRW 0.03218312346、128 令牌环 0.03154751446，均使用需求占比。另生成 2,000 个未参与实现的新配置，改变节点数、键数、逐节点占用与有理数预算，区间均一致。四键内部可行区间反例复算为 [5/12, 7/12]。结论依赖同速节点、单主键及固定的冷键均匀份额。运行 `python -m unittest discover -s tests -v` 通过 11 项。

<details>
<summary>从冻结提交的项目目录重放本轮独立核验</summary>

```bash
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import csv,json,random
from collections import defaultdict
from fractions import Fraction as F
from statistics import median
from capacity import capacity_interval
from experiment import replay
from report import report

def oracle(c,h,R):
    K,N=sum(c),len(c); lo,hi=F(1,K),F(1)
    for j,occ in enumerate(c):
        # Evaluate the node's load at p=0 and 1, then clip the full domain.
        y0=F(occ-(j==h),K-1); y1=F(j==h); slope=y1-y0
        if slope==0:
            if N*y0>R:return None
        else:
            crossing=(R/N-y0)/slope
            if slope>0:hi=min(hi,crossing)
            else:lo=max(lo,crossing)
    return (lo,hi) if lo<=hi else None
def rows(path):
    with open(path) as f:return list(csv.DictReader(f))
tags=lambda r:tuple(r[k] for k in ['case','seed','method','vnodes','event'])
ns=defaultdict(list)
for n in rows('evidence/study/nodes.csv'):ns[tags(n)].append(n)
endpoints=defaultdict(list); sparse=0
for r in rows('evidence/study/observations.csv'):
    nodes=ns[tags(r)]; counts=[int(x['keys']) for x in nodes]
    owner=next(i for i,x in enumerate(nodes) if x['hot_owner']=='1')
    result=oracle(counts,owner,F(r['headroom']))
    actual=(F(r['hot_share_min']),F(r['hot_share_max'])) if r['capacity_feasible']=='1' else None
    assert result==actual
    if r['case']=='sparse' and actual is None:sparse+=1
    if r['case']=='standard' and r['event']=='base' and actual:
        endpoints[r['method'],r['vnodes']].append(actual[1])
print('observations',len(ns),'sparse empty',sparse,'median upper',*[float(median(endpoints[k])) for k in [('hrw','0'),('ring','128')]])
rng=random.Random(202612017)
for _ in range(2000):
    n=rng.randrange(1,15); k=rng.randrange(2,140); placed=rng.choices(range(n),k=k)
    counts=[placed.count(j) for j in range(n)]; owner=placed[0]; R=F(rng.randrange(1,100),rng.randrange(1,30))
    assert capacity_interval(counts,owner,R)==oracle(counts,owner,R)
print('additional rational capacity cases',2000)
c=json.load(open('configs/interior.json')); rs,ns=replay(c)
r=next(r for r in rs if r['method']=='hrw' and r['event']=='base')
print('interior interval',r['hot_share_min'],r['hot_share_max'])
for p in ('99999999999999999999/100000000000000000000','1'):
    c={'seeds':[11],'virtual_nodes':[128],'cases':[dict(name='edge',nodes=16,keys=4096,hot_share=p)]}
    r,_=replay(c); count=report(c,r).split('strictly reversed the ranking on **')[1].split('**')[0]
    print('edge reversal',p,count)
    assert count==('0/1' if p=='1' else '1/1')
PY
```

```text
observations 240 sparse empty 120 median upper 0.032183123458263706 0.0315475144645659
additional rational capacity cases 2000
interior interval 5/12 7/12
edge reversal 99999999999999999999/100000000000000000000 1/1
edge reversal 1 0/1
```

</details>
