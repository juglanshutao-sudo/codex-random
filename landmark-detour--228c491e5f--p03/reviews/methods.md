# P03 方法与实现独立评审

2026-12-01 UTC，评审人 /root/methods。冻结提交 `2d263364d9d8180bbc0638b1cb31cc735fb6f2f2`，项目 `landmark-detour--228c491e5f--p03`，`grid.py` SHA-256 `7d7b194c6a9c47a6e8a4affe15f8baa53099285f4ad09497a14fb8df53459548`。运行环境 CPython 3.12.14。

## 裁决与方法

三张预设屏障图上，独立从查询行重算的 median 展开数降幅依次为 80.2198%、80.6389%、81.3913%，均超过 20% 门槛。以独立字符解释器从地图重算 2250 行距离，全部与原表一致。预注册是固定端点和有限工作负载的确定性假设，不需用查询行的标准误差外推到图总体。各尺寸只有一种交错门洞布局，终点刻意跨越所有屏障。开阔、封墙两类负对照与三档预算分开解读。

建图逐个地标 BFS，主样本是无向图，正反数据共用。在有向图上只取两个有向三角不等式的有限差及零。有向分量缺项可能使启发式不一致，搜索的较短 g 重开与目标有效出队规则符合可采纳启发式下的正确性条件。Dijkstra、曼哈顿与 ALT 共用堆排序与目标终止点，端点逐对相同。预算成本按有向邻接扫描计算，每图每预算含一次索引成本；盈亏次数单位未计堆、字典与地标求界，不能用于推断运行时间。独立穷举所有含至少一块通地的 1295 张 2×2 地图，覆盖点、墙、四种有向格、每个可用预算与所有有序端点；69840 次验证距离、路径逐边及有限真距的可采纳性，全部通过。

## 反例、影响与验收

以两行 `...` 和 `.` 为用户地图，运行 `python3 -B detour.py route /tmp/methods-228c491e5f/ragged.txt --start 0,0 --goal 0,1 --budget 1`。退出 1 并输出 `IndexError: string index out of range`，定位 `grid.py` 的邻行下标。第二行长度尚未检查，上一行构造邻接时已访问。影响是常见手工地图输入的诊断与 CLI 一致性。验收应得到说明矩形要求的干净退出并通过登记地图重放。冻结版的 unittest 发现 0 项，建议把此反例与有向缺项的路径测试加入回归。

## 已执行命令及证据

在项目目录，`python3 -B -m unittest -v` 显示 0 tests。`PYTHONDONTWRITEBYTECODE=1 python3 -B detour.py study --out /tmp/methods-228c491e5f/p03` 重建九张图、45 份分组记录、2250 个方法查询。`diff -qr evidence/main /tmp/methods-228c491e5f/p03` 返回 0。


## 独立计算的实际命令

在冻结项目目录执行以下命令即可复核独立运算。

```sh
python3 -B - <<'PY'
from itertools import product
from collections import defaultdict,deque
from pathlib import Path
from statistics import median
import csv,sys
sys.path.insert(0,str(Path.cwd()))
from grid import Grid,Landmarks,search

def neighbors(rows,u):
    w=len(rows[0]); x,y=u%w,u//w
    for ch,dx,dy in [('>',1,0),('<',-1,0),('^',0,-1),('v',0,1)]:
        a,b=x+dx,y+dy
        if rows[y][x] in ('.',ch) and 0<=b<len(rows) and 0<=a<w and rows[b][a]!='#':
            yield b*w+a
def oracle(rows,start):
    q=deque([start]); d={start:0}
    while q:
        u=q.popleft()
        for v in neighbors(rows,u):
            if v not in d: d[v]=d[u]+1; q.append(v)
    return d
maps=queries=0
for cells in product('.#<>^v',repeat=4):
    if all(c=='#' for c in cells): continue
    rows=[''.join(cells[:2]),''.join(cells[2:])]; g=Grid(rows); maps+=1
    for k in range(min(4,len(g.out))+1):
        idx=Landmarks(g,k)
        for s in g.out:
            truths=oracle(rows,s)
            for t in g.out:
                z=search(g,s,t,idx.bound); d=truths.get(t); queries+=1
                assert z.distance==d
                if d is None: assert z.path==[]
                else:
                    assert idx.bound(s,t)<=d and len(z.path)==d+1
                    assert z.path[0]==s and z.path[-1]==t
                    assert all(b in neighbors(rows,a) for a,b in zip(z.path,z.path[1:]))
print('all 2x2 maps/configuration-queries',maps,queries)
root=Path('evidence/main'); groups=defaultdict(dict); dists={}
raw=list(csv.DictReader((root/'queries.csv').open()))
for row in raw:
    name=row['map']; w=int(name.split('-')[1].split('x')[0])
    s=int(row['sy'])*w+int(row['sx']); t=int(row['ty'])*w+int(row['tx'])
    if (name,s) not in dists:
        dists[name,s]=oracle((root/'maps'/(name+'.txt')).read_text().splitlines(),s)
    true=dists[name,s].get(t)
    assert row['distance']==('' if true is None else str(true))
    groups[name,row['method']][(s,t)]=int(row['expanded'])
for name in sorted(set(row['map'] for row in raw)):
    a,b=(groups[name,method] for method in ('alt4','manhattan'))
    assert len(a)==len(b)==50 and a.keys()==b.keys()
    if name.startswith('barrier'):
        print(name,1-median(a.values())/median(b.values()))
print('raw method-queries',len(raw))
PY
```
