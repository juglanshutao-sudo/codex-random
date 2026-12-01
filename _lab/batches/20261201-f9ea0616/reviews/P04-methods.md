# P04 · Lift Traffic 方法审查

批次 20261201-f9ea0616。评审任务 `/root/catalog` 独立于项目研究与实现，使用 CPython 3.12.14。

| V1 审查对象 | Git 提交或 SHA-256 |
| --- | --- |
| 提交 | `543399f1ebb668829cb3a43bc13fd59105671cb1` |
| `evidence/preregistration.md` | `7343c9144a9a87cb2b6572ee0ae55a27d4abb7a4eea22b35b581d888680aea95` |
| `lift.py` | `f520102823378252561f1a7ecd05cfaccb77c5cc2b22c5bb258b661929379943` |
| `evidence/baseline/replicates.csv` | `10323a43e076df696d100ca6709cf0f391de45b92a9bd32990fb8888054f8d83` |

## V1 独立核查

从 14,199 个到客事件和 56,796 份乘客时间对复算 576 次政策运行的等待、旅程及最近秩尾部指标，校验各时刻载荷、最大载荷及已占座位楼层数同乘客总位移相等。每个小区组分别重做 10,000 次完整成对迹线的自助抽样，12 个置信区间均复现。在主设置下，最近策略减扫描策略的平均迹线 p95 等待为 43.561 秒，95% 区间 [26.898, 60.821]。预设下界超过 10 秒。原始五项手算测试通过。

检查调度函数的可见信息仅含当前楼层、方向、车内目的楼层、厅呼方向及其最早到客顺序。到达之前的行程不会改变早先决策；上车前保持厅呼方向而改变隐藏目的地的实验保持相同上车时刻。

### 最终复验通过

对最终主程序 `lift.py`（SHA-256 `0e5d212c5491c9b8c14bdb8292fb5cfef681d63e8165ee2d3e65c5a76a6946e3`）和敏感性程序 `sensitivity.py`（`3d3cb9d3c68d3353555e265d9adbc3d291851e4adb1cb14cb1026166019531f3`）重新执行 `sha256sum -c evidence/v3.sha256`、`python3 -B check.py`、`python3 -B sensitivity.py /tmp/f9methods/lift-sensitivity` 与 `diff -r evidence/sensitivity /tmp/f9methods/lift-sensitivity`。10 条指纹、7 项测试通过，192 次补充运行（17,416 趟乘客旅程）的两份输出逐字节一致。还从补充迹线逐组重抽配对区间，检查到客时序、隐藏目的楼层以及关门瞬间两种约定的手算反例。8 秒停站下估计 10.827 秒，区间 [−18.832, 41.693]，证据不足以断言仍有超过 10 秒的改善。4 秒结果仅适用于所述模型。

## 可重做的独立检查

在项目目录执行。先将以下各段以其标注文件名保存于 `/tmp/f9methods/`（`mkdir -p /tmp/f9methods`）。逐段命令与校验脚本如下。

<details><summary>p04_check.py</summary>

`PYTHONPATH=. python3 -B /tmp/f9methods/p04_check.py` · SHA-256 `32c8bd86860893a08fd4a559a147a52d8ccf0330345d7951511518cc89824ac7`

```python
import csv,gzip,json,random,math
from collections import defaultdict,Counter
from statistics import mean
from pathlib import Path
def source(f):
    p=Path('evidence/baseline')/f
    with (gzip.open(p,'rt') if p.suffix=='.gz' else open(p)) as h:yield from csv.DictReader(h)
lookup={}
for r in source('traces.csv.gz'):
    key=tuple(r[k] for k in ('profile','rate_per_min','seed','id'))
    assert key not in lookup
    lookup[key]=[int(r[k]) for k in ('arrival_ms','origin','destination')]
groups=defaultdict(list)
for r in source('rides.csv.gz'):
    profile,rate,cap,seed,policy,i=[r[k] for k in ('profile','rate_per_min','capacity','seed','policy','id')]
    arrival,origin,dest=lookup[(profile,rate,seed,i)]
    board,exitms=map(int,[r['board_ms'],r['exit_ms']]); distance=abs(dest-origin)
    assert board>=arrival and exitms-board>=distance*3000
    groups[(profile,rate,cap,seed,policy)].append((i,arrival,board,exitms,distance))
deltas=defaultdict(dict);total=0
for r in source('replicates.csv'):
    key=tuple(r[k] for k in ('profile','rate_per_min','capacity','seed','policy'))
    rec=groups.pop(key); total+=len(rec);capacity=int(key[2])
    assert len({x[0] for x in rec})==len(rec)==int(r['passengers'])
    waits=sorted((b-a)/1000 for _,a,b,e,d in rec)
    journeys=sorted((e-a)/1000 for _,a,b,e,d in rec)
    p=math.ceil(.95*len(waits))-1
    for col,v in [('p95_wait_s',waits[p]),('mean_wait_s',mean(waits)),('p95_journey_s',journeys[p]),('mean_journey_s',mean(journeys)),('long_fraction',sum(x>120 for x in waits)/len(waits)),('seat_load_fraction',sum(rr[-1] for rr in rec)/(capacity*int(r['distance_floors'])))]:
        assert abs(float(r[col])-v)<1e-10,(key,col,v,r[col])
    net=Counter()
    for _,a,b,e,d in rec:net[b]+=1;net[e]-=1
    n=peak=0
    for t in sorted(net):n+=net[t];peak=max(n,peak);assert 0<=n<=capacity
    assert n==0 and peak==int(r['peak_load'])
    deltas[key[:4]][key[4]]=waits[p]
assert not groups
with open('evidence/baseline/groups.json') as f: cells=json.load(f)
for g in cells:
    cell=(g['profile'],str(g['rate_per_min']),str(g['capacity']))
    delta=[deltas[cell+(str(i),)]['nearest']-deltas[cell+(str(i),)]['sweep'] for i in range(100,124)]
    assert abs(mean(delta)-g['delta_s'])<1e-10
    rng=random.Random(83049)
    dist=sorted(sum(delta[int(rng.random()*24)] for _ in range(24))/24 for _ in range(10000))
    assert all(abs(a-b)<1e-10 for a,b in zip(g['ci95_s'],[dist[249],dist[9749]]))
print(len(lookup),'arrivals;',total,'rides;',len(deltas)*2,'policy runs;',len(cells),'bootstrap confidence intervals match')
```

</details>

<details><summary>p04_sensitivity.py</summary>

`PYTHONPATH=. python3 -B /tmp/f9methods/p04_sensitivity.py` · SHA-256 `d0b7e35cf695ec72cedd22e32a08b7280b9795a6fe17e3dc7d5dfab95271397b`

```python
import json,csv,random
from statistics import mean
from collections import defaultdict
from lift import Rider,replay
a=Rider(0,0,0,5)
for p in ('sweep','nearest'):
    assert replay([a],p).rides[0]==replay([a,Rider(1,100000,3,0)],p).rides[0]
    b=lambda dest:Rider(1,0,3,dest)
    assert replay([a,b(7)],p).rides[1][0]==replay([a,b(11)],p).rides[1][0]
    e=[Rider(0,0,0,1),Rider(1,4000,0,1)]
    assert replay(e,p).rides[0]==(0,11000) and replay(e,p,admit_at_close=True).rides[0]==(0,7000)
pairs=defaultdict(dict)
for r in csv.DictReader(open('evidence/sensitivity/replicates.csv')):
    pairs[(int(r['dwell_ms']),r['admit_at_close']=='True',int(r['seed']))][r['policy']]=float(r['p95_wait_s'])
for g in json.load(open('evidence/sensitivity/groups.json')):
    ds=[pairs[(g['dwell_ms'],g['admit_at_close'],i)]['nearest']-pairs[(g['dwell_ms'],g['admit_at_close'],i)]['sweep'] for i in range(100,124)]
    assert abs(mean(ds)-g['delta_s'])<1e-10
    rng=random.Random(83049)
    z=sorted(sum(ds[int(rng.random()*24)] for k in range(24))/24 for j in range(10000))
    assert max(abs(a-b) for a,b in zip(g['ci95_s'],[z[249],z[9749]]))<1e-10
print('causality, destination blindness, close boundary and four independent bootstrap intervals pass')
```

</details>

