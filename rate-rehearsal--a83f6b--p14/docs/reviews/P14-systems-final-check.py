"""Run with the pinned P14 project directory as argument."""
from collections import deque
from itertools import product
from pathlib import Path
import json,re,subprocess,sys,tempfile
P=Path(sys.argv[1]).resolve()
A=['A','B','C','D'];goal=(2,3,1,2)
edges=[('ab','A','B',3,2,0),('bc','B','C',1,3,0),('ac','A','C',2,4,0),('cc','C','C',3,3,3),('cd','C','D',2,1,0),('da','D','A',1,1,2)]
def marking(counts): return tuple(init+counts[A.index(src)]*prod-counts[A.index(dst)]*cons for _,src,dst,prod,cons,init in edges)
def feasible(cap):
    if any(v>c for v,c in zip(marking((0,)*4),cap)):return False
    q=deque([(0,)*4]);seen=set(q)
    while q:
        n=q.popleft()
        if n==goal:return True
        mark=marking(n)
        for i,a in enumerate(A):
            if n[i]>=goal[i] or any(dst==a and mark[j]<cons for j,(_,_,dst,_,cons,_) in enumerate(edges)):continue
            nxt=tuple(ni+int(i==j) for j,ni in enumerate(n))
            if nxt not in seen and all(v<=c for v,c in zip(marking(nxt),cap)):
                q.append(nxt);seen.add(nxt)
    return False
# Bound each capacity by total material that could appear on this edge during one period.
ranges=[range(init+goal[A.index(src)]*p+1) for _,src,dst,p,c,init in edges]
caps=sorted(product(*ranges),key=sum)
for count,cap in enumerate(caps,1):
    if feasible(cap):opt=sum(cap);break
else:raise AssertionError('no periodic schedule')
print('capacity-space BFS optimum',opt,'first feasible capacity',cap,'candidates through first feasible',count)
def graph(edges):return {'actors':A,'channels':[dict(zip(('name','src','dst','prod','cons','initial'),e)) for e in edges]}
def run(*a,rc=0):
    r=subprocess.run([sys.executable,'-B','rate.py',*map(str,a)],cwd=P,text=True,capture_output=True)
    assert r.returncode==rc,r.stderr;return r.stdout or r.stderr
with tempfile.TemporaryDirectory() as d:
    root=Path(d);src=root/'model.json';src.write_text(json.dumps(graph(edges)))
    for budget,status in [(1,'prefix_limit'),(100000,'exact')]:
        out=root/f'proof-{budget}.json';s=run('optimize',src,'--budget',budget,'-o',out);print(s.strip())
        assert 'Storage search: '+status in s
        lo,hi=map(int,re.search(r'Optimum bounds: \[(\d+), (\d+)\]',s).groups())
        assert lo<=opt<=hi and (status!='exact' or lo==hi==opt)
        r=json.loads(out.read_text());assert sum(r['peaks'].values())==hi and 'Verified certificate' in run('verify',src,out)
        n=[0]*4;peaks=marking(n)
        for a in r['firings']:
            assert all(marking(n)[i]>=c for i,(_,_,dst,_,c,_) in enumerate(edges) if dst==a)
            n[A.index(a)]+=1;peaks=tuple(map(max,zip(peaks,marking(n))))
        assert tuple(n)==goal and sum(peaks)==hi
        r['peaks']['ab']+=1;out.write_text(json.dumps(r));assert 'incorrect peaks' in run('verify',src,out,rc=2)

    long={'actors':['A','B'],'channels':[{'name':'wire','src':'A','dst':'B','prod':32,'cons':35}]}
    src.write_text(json.dumps(long));out=root/'long.json';s=run('optimize',src,'-o',out)
    # Independent bounded reachability for one FIFO; neither actor may overrun its period.
    def can_finish(limit):
        queue=deque([(0,0)]);seen=set(queue)
        while queue:
            a,b=queue.popleft()
            if (a,b)==(35,32):return True
            for t in [(a+1,b),(a,b+1)]:
                if t not in seen and t[0]<=35 and t[1]<=32 and 0<=32*t[0]-35*t[1]<=limit:
                    queue.append(t);seen.add(t)
        return False
    optimum=next(c for c in range(1121) if can_finish(c))
    lo,hi=map(int,re.search(r'Optimum bounds: \[(\d+), (\d+)\]',s).groups())
    assert 'Storage search: length_limit' in s and lo<=optimum<=hi and 'Verified certificate' in run('verify',src,out)
    print('Length-capped 67 firings: independently exact',optimum,'reported bounds',lo,hi,'replayed')
