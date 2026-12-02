# P03 方法与实现独立评审

2026-12-01 UTC，评审者任务 `/root/science_methods`，角色为独立研究评审乙。未参与项目实现或改动项目源码。Python 3.12.14。受审快照 V1，提交 `08c59dc8ac931df815b3ba396a6ce5bfbf0a56ce`，仓库 tree `ec6ce3ed54dabfefb75a5744f079cde9b63a310f`，随快照 diff.patch 的 SHA-256 为 `a0d637da390279b59364f0ea349b95417d487388777ccafdbd93641f886fe441`。

冻结数据的结构与摊销结果通过，报告入口待修。阅读 mesh.py、report.py、docs/preregistered.md、README.md，核对 evidence/full 的逐轮时长、指标以及 evidence/results.md。三方法在同一 CSR 算子、同一向量与同一热身流程下分块随机执行；原序零增量成本适用于已有原始坐标，而重排后的向量须复用。用物理网格坐标直接枚举相邻边，再映到新位置，核对五个案例的十五组结构指标，包括 512²。以原始 7 个块时长重算所有 195 行的正收益轮数和回本门槛。冻结发布样本全部吻合。单机器单个大网格的 112 次回本不构成跨机器结论。

**P03-M1（中等，待作者修正）**。报告仅验证任意六个尺寸、各有五个种子。下方变异实验保留原始测量值，把 10³ 打乱标号案例改标为 7×7，把 71 号种子改成 999；报告依然宣布 H1 成立。对相同维度与种子的重复方法行，字典也会覆盖旧行。读者可能基于缺少预定单元的表发表通过声明。请 P03 负责人校验准确尺寸、编号条件、种子与方法，拒绝主实验中的重复或缺行，并在修正版本用相同输入复验。冻结表上 H1/H2 的结论不受此事影响。

## 原始挑战与观察

在对应提交的项目目录中运行。以下命令内嵌完整输入，可在同版本项目目录直接重放。

```sh
PYTHONPATH=. python -B - <<'PY'
import csv, math
from collections import defaultdict
from pathlib import Path
from statistics import median
import numpy as np
from mesh import graph, ordering, permute, metrics
def oracle(shape, shuffle, seed):
    n=math.prod(shape)
    orig=np.random.default_rng(seed).permutation(n) if shuffle else np.arange(n)
    grid=np.arange(n).reshape(shape)
    edges=[(v[:-1].ravel(),v[1:].ravel()) for v in [grid.swapaxes(0,k) for k in range(len(shape))]]
    A=permute(graph(shape),orig)
    for m in ('input','degree','rcm'):
        p=ordering(A,m)
        pos=np.argsort(orig[p]); left=np.arange(n); bw=0
        for u,v in edges:
            u,v=pos[u],pos[v]
            bw=max(bw,int(max(abs(u-v),default=0)))
            np.minimum.at(left,u,v); np.minimum.at(left,v,u)
        yield m,(bw,int(sum(np.arange(n)-left)))
rows=list(csv.DictReader(open('evidence/full/metrics.csv')))
raw=defaultdict(dict)
def key(r): return r['shape'],r['graph'],r['label'],r['seed']
for r in csv.DictReader(open('evidence/full/timings.csv')):
    raw[key(r)][int(r['block']),r['method']]=int(r['elapsed_ns'])/int(r['repeats'])
for r in rows:
    times=raw[key(r)]; m=r['method']
    delta=[times[i,'input']-times[i,m] for i in range(7)]
    assert int(r['positive_blocks'])==sum(x>0 for x in delta)
    assert r['break_even_calls']==(str(math.ceil(int(r['setup_ns'])/median(delta))) if min(delta)>0 else '')
for shape,shuffle,seed in [((32,32),True,11),((8,128),True,23),((10,10,10),True,71),((21,21,21),False,53),((512,512),True,11)]:
    for method,expected in oracle(shape,shuffle,seed):
        rec=next(r for r in rows if key(r)==('x'.join(map(str,shape)),'grid','shuffled' if shuffle else 'natural',str(seed)) and r['method']==method)
        assert expected==tuple(int(rec[c]) for c in ('bandwidth','profile'))
print('15 independent edge-coordinate checks, 195 paired amortization calculations passed')
from tempfile import TemporaryDirectory
import subprocess,sys
with TemporaryDirectory() as d:
    mutant=[r.copy() for r in rows]
    for row in mutant:
        if row['label']=='shuffled' and row['shape']=='10x10x10':
            row['shape']='7x7'
        if row['seed']=='71':
            row['seed']='999'
    with (Path(d)/'metrics.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(mutant)
    out=subprocess.run([sys.executable,'-B','report.py',d],capture_output=True,text=True)
    print('exit',out.returncode)
    print(*(s for s in out.stdout.splitlines() if '7x7' in s or 'H1 在本样本' in s),sep='\n')
PY
```

原始标准输出如下，挑战脚本返回 0。

```text
15 independent edge-coordinate checks, 195 paired amortization calculations passed
exit 0
| 7x7 | 0.0810 | 0.0926 | 0.1595 | 0.2281 |
H1 在本样本 成立。
```
