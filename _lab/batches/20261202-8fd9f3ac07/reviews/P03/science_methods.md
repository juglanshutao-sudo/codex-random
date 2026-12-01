# P03 · 并路电阻簿的独立网络解与删边实验

评审人 `/root/science_methods`，方法与原始证据职责。审查版本 `c3a64ad007ba2fd3687d3b9f0d48584cbcee1e40`，目录 `current-weave--8fd9--p03`。Python 3.12.14，复核工具 SymPy 1.14.0。

**结论。** 重新从每个输入电路构造拉普拉斯矩阵，以矩阵树定理的两个子式行列式比独立计算两端等效电阻。DFS 枚举有限简单路径，求最短串联电阻。对每条记录核对欧姆定律、功率和带符号的节点电流。27 个输入、253 条原始支路和 253 次删边的状态及数值重算相符。29 个删除后的网络开路，其中 1 个输入在删除前即开路，219 个端电阻升高，5 个端电阻保持不变。20 个解析格点与 H1 相符；失衡桥横臂电流 −1/11 A、ΔR=1/55 Ω 与 H2 相符。主比较使用相同的电阻网络和同一对源汇，确定性结果无需抽样误差。

**M1 · 中优先级，负责人 P03。** 独立比较显示，删边前的有向电流和该边欧姆数都相同，删边损失依然能不同。用 e=1 Ω 与另一条 1 Ω 边并联，e 带 1/2 A，删除后 ΔR=1/2 Ω。给 e 串接 2 Ω 并将另一路设为 3 Ω，e 仍带 1/2 A，删除后 ΔR=3/2 Ω。两例分别是完整网络 1/2→1 Ω 与 3/2→3 Ω。比较项目的精确重解与利用边两端有效电阻的删边公式时，这对控制可以区分电流与边的可替代程度；同时应保留横臂零流、悬枝脱落、端口断开三类边界。

## 可重复的审查命令

从所列版本检出项目，在项目根目录把下列 Python 代码交给 `python3 -B` 执行。脚本只读取项目证据。断言核对完整表格，输出报告用到的计数。

```python
import csv,json
from fractions import Fraction as F
from collections import defaultdict,Counter
from pathlib import Path
import sympy as sp
p=Path('evidence/study')
get=lambda path:list(csv.DictReader((p/path).open()))
cases=json.loads((p/'circuits.json').read_text())
metrics={r['case']:r for r in get('metrics.csv')}
branches={(r['case'],r['edge']):r for r in get('branches.csv')}
outages={(r['case'],r['edge']):r for r in get('deletions.csv')}
def oracle(c,skip=None,paths=False):
    edges=[(i,u,v,F(r)) for i,u,v,r in c['edges'] if i!=skip]; s,t=c['source'],c['sink']
    adj=defaultdict(list)
    for i,u,v,r in edges: adj[u].append((v,r)); adj[v].append((u,r))
    comp={s}; todo=[s]
    while todo:
        u=todo.pop()
        for v,r in adj[u]:
            if v not in comp: comp.add(v);todo.append(v)
    if t not in comp: return None,None
    # Ground t, then take the all-minors matrix-tree ratio R=det(L without s)/det(L).
    nodes=sorted(comp-{t}); idx={u:i for i,u in enumerate(nodes)}; L=sp.zeros(len(nodes))
    for _,u,v,r in edges:
        if u not in comp: continue
        g=sp.Rational(r.denominator,r.numerator)
        if u!=t: L[idx[u],idx[u]]+=g
        if v!=t: L[idx[v],idx[v]]+=g
        if u!=t and v!=t: L[idx[u],idx[v]]-=g; L[idx[v],idx[u]]-=g
    R=F(L.minor_submatrix(idx[s],idx[s]).det(method='domain-ge')/L.det(method='domain-ge'))
    if not paths: return R,None
    def lengths(u,visited):
        if u==t: yield F(0)
        else:
            for v,r in adj[u]:
                if v not in visited:
                    for other in lengths(v,visited|{v}): yield r+other
    return R,min(lengths(s,{s}))
counts=Counter()
for name,c in cases.items():
    r,d=oracle(c,paths=True); m=metrics[name]
    if r is None: assert m['status']=='open'
    else:
        assert r==F(m['effective_ohm']) and d==F(m['shortest_ohm']) and (d-r)/r==F(m['relative_bias'])
        net=Counter(); power=0
        for i,u,v,x in c['edges']:
            b=branches[name,i]; curr=F(b['current_A']);res=F(x)
            if b['from_V']: assert F(b['from_V'])-F(b['to_V'])==curr*res
            else: assert curr==0 and not b['to_V']
            net[u]+=curr;net[v]-=curr;power+=res*curr**2
        assert power==r and net[c['source']]==1 and net[c['sink']]==-1
        assert all(v==0 for u,v in net.items() if u not in (c['source'],c['sink']))
    for i,*_ in c['edges']:
        new,_=oracle(c,skip=i); o=outages[name,i]
        if new is None: assert o['after_status']=='open' and not o['delta_ohm']; counts['open']+=1
        else:
            delta=new-r; assert new==F(o['after_ohm']) and delta==F(o['delta_ohm']) and delta>=0
            counts['zero' if not delta else 'positive']+=1
print("cases",len(cases),"branches",len(branches),"outages",len(outages),dict(counts))
for nodes,edges in [(['s','t'],[['e','s','t',1],['alt','s','t',1]]),(['s','a','t'],[['e','s','a',1],['rest','a','t',2],['alt','s','t',3]])]:
    c={'nodes':nodes,'edges':edges,'source':'s','sink':'t'}
    r,_=oracle(c); new,_=oracle(c,'e'); print("controlled R, R after, delta",r,new,new-r)
```

签署 `/root/science_methods`。
