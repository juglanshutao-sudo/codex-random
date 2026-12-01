# P03 方法与实现独立复验

2026-12-01 UTC，评审人 /root/methods。冻结提交 `61d4e7750b1cc2af7562565d5b5b0096c692e9dc`，项目 `landmark-detour--228c491e5f--p03`。CPython 3.12.14。`grid.py` SHA-256 为 `9928cbee0036727b8aa5496feec3b53be60b8f0798d8332bf6124094067cca95`，`sensitivity.py` 为 `c327a538f85c33dae11c1af3eade38b75a02bb8aeeb461641051d65f400812d6`。

**初评问题已闭环。** 原始短行地图 `...\n.\n` 在 `route` 入口得到退出码 2 与明确的矩形地图诊断，无 traceback。新版发现 3 项 unittest，均通过。再次执行初评独立的 2×2 穷举，1295 种有向、无向及断连地图共 69840 个预算和端点组合全部正确。九图的原始 2250 条方法查询在旧版和本版之间逐字节相同。

独立从三张屏障地图的 ASCII 字符构建坐标图，自行 BFS 得到角点距离，再用单独实现的优先队列及协议破平局规则复核 450 条敏感性查询。两法的最短路长度、起点下界、节点展开、扫描数、推入堆、弹出堆及过期弹出均与逐条记录一致。全部 150 对跨墙查询 ALT4 的起点界等于真距；同侧查询 150/150 边扫描持平。均匀端点在三个尺寸的平均节约为 239.62、720.68、1200.94；其中分别有 3、2、3 对扫描数反而增加。冻结的跨墙样本、改用端点分布的探索性样本与专门搜索的反例在文档中有区分。

独立重跑筛选的 9×9 图，(6,1) 到 (2,5) 的两法起点估价与真距均为 8。曼哈顿展开 8、扫描 27，ALT4 展开 16、扫描 51。封墙示例的两个连通分量编号 0 与 13，分别含 189 个顶点。README 正确限定搜索忽略缺项时的遍历成本。该样本支持角点收益取决于查询选择，在固定样本之外没有总体节约概率的估计。

## 复现记录

在冻结项目目录运行。主研究与新增敏感性记录均逐字节重建。

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 -B -m unittest -q
python3 -B detour.py study --out /tmp/methods-228c491e5f/p03-c
diff -qr evidence/main /tmp/methods-228c491e5f/p03-c
python3 -B detour.py sensitivity --out /tmp/methods-228c491e5f/p03-c-sense
diff -qr evidence/sensitivity /tmp/methods-228c491e5f/p03-c-sense
```


## 独立复算及原反例命令

在同一目录执行。

```sh
python3 -B - <<'PY'
from pathlib import Path
from collections import deque,defaultdict
from heapq import heappush,heappop
from statistics import mean
import csv,json,subprocess,tempfile,sys
def graph(rows):
    h,w=len(rows),len(rows[0]); nodes={(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c=='.'}
    return {(x,y):[v for v in ((x-1,y),(x+1,y),(x,y+1),(x,y-1)) if v in nodes] for x,y in nodes}
def flood(g,s):
    d={s:0}; q=deque([s])
    while q:
        u=q.popleft()
        for v in g[u]:
            if v not in d:d[v]=d[u]+1;q.append(v)
    return d
def run(g,s,t,h):
    queue=[(h(s),0,s[1],s[0])]; gbest={s:0}; expands=scans=pops=stale=0; pushes=1
    while queue:
        _,neg,y,x=heappop(queue); pops+=1; u=(x,y)
        if -neg!=gbest[u]:stale+=1;continue
        if u==t:return [-neg,h(s),expands,scans,pushes,pops,stale]
        expands+=1; scans+=len(g[u])
        for v in g[u]:
            nd=1-neg
            if nd<gbest.get(v,10**10):
                gbest[v]=nd; heappush(queue,(nd+h(v),-nd,v[1],v[0]));pushes+=1
def check(rows,s,t):
    g=graph(rows); w,h=len(rows[0]),len(rows)
    d=[flood(g,l) for l in [(0,0),(w-1,0),(w-1,h-1),(0,h-1)]]
    return [run(g,s,t,lambda u: abs(u[0]-t[0])+abs(u[1]-t[1])),
            run(g,s,t,lambda u:max(abs(tab[t]-tab[u]) for tab in d))]
data=list(csv.DictReader(open('evidence/sensitivity/queries.csv')))
maps={}; saves=defaultdict(list)
for r in data:
    name=r['map']; key=name,r['sample']
    if name not in maps: maps[name]=Path('evidence/main/maps',name+'.txt').read_text().splitlines()
    s,t=tuple((int(r[v+'x']),int(r[v+'y'])) for v in 'st')
    m,a=check(maps[name],s,t)
    for label,out in [('manhattan',m),('alt4',a)]:
        assert out==[int(r['distance'])]+[int(r[label+'_'+k]) for k in ('bound','expanded','edge_scans','heap_pushes','heap_pops','stale_pops')]
    saves[key].append(m[3]-a[3]); assert int(r['saved_scans'])==m[3]-a[3]
for i in csv.DictReader(open('evidence/sensitivity/groups.csv')):
    x=saves[i['map'],i['sample']]; assert len(x)==50 and mean(x)==float(i['mean_saved'])
print('sensitivity',len(data),len(saves))
small=Path('examples/connected-9x9.txt').read_text().splitlines()
m,a=check(small,(6,1),(2,5)); print('9x9',m[:4],a[:4])
assert m[:4]==[8,8,8,27] and a[:4]==[8,8,16,51]
with tempfile.TemporaryDirectory() as tmp:
    rag=Path(tmp)/'bad';rag.write_text('...\n.\n')
    res=subprocess.run([sys.executable,'-B','detour.py','route',str(rag),'--start','0,0','--goal','0,1','--budget','1'],capture_output=True,text=True)
    print('ragged',res.returncode,res.stderr.strip());assert res.returncode==2 and 'rectangular' in res.stderr and 'Traceback' not in res.stderr
PY
```
