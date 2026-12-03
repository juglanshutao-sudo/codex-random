"""A branching-tree CLI oracle for traces before, during and after a reconnection."""
import subprocess
import sys
from collections import deque
mod=998244353
n=15
fn={v:(v%5-2,v*13-73) for v in range(1,n+1)}
adj={v:set() for v in fn}
lines=[str(n)]+[f"{a} {b}" for a,b in fn.values()]
expected=[]
def op(command,result):
    lines.append(command)
    expected.append(result)
def link(u,v):
    adj[u].add(v);adj[v].add(u);op(f"link {u} {v}","OK")
def cut(u,v):
    adj[u].remove(v);adj[v].remove(u);op(f"cut {u} {v}","OK")
def route(u,v):
    back={u:None}
    q=deque([u])
    while q:
        a=q.popleft()
        if a==v:
            vertices=[]
            while a is not None:
                vertices.append(a);a=back[a]
            return vertices[::-1]
        for b in adj[a]:
            if b not in back:
                q.append(b);back[b]=a
    return []
for v in range(2,n+1):
    link(v//2,v)
checked=disconnected=0
for stage in range(3):
    for u in fn:
        for v in fn:
            x=u-v-stage
            steps=[]
            for p in route(u,v):
                a,b=fn[p];x=(a*x+b)%mod;steps.append(f"{p}={x}")
            disconnected+=not steps
            checked+=len(steps)
            op(f"trace {u} {v} {u-v-stage}","TRACE "+" ".join(steps) if steps else "DISCONNECTED")
    if stage==0:cut(2,5)
    if stage==1:
        link(13,10)
        fn[13]=(0,-19);op("set 13 0 -19","OK")
p=subprocess.run([sys.executable,"-B","forest.py"],input="\n".join(lines)+"\n",text=True,capture_output=True)
assert p.returncode==0 and p.stdout.splitlines()==expected
print("all-pair traces",3*n*n,"disconnected",disconnected,"intermediate vertices",checked,
      "all output rows",len(expected),"mismatches 0")
