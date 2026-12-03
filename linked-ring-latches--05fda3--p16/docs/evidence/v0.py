"""Independent V0: derive allowed flips by simple ring tests and compare the full edge sets."""
from itertools import product
from collections import deque

def legal(state,ring):
    return ring==0 or ring==1 or (state & ((1<<(ring-1))-1)) == 1<<(ring-2)

def closure(start,levers):
    dist={start:0}; todo=deque([start])
    while todo:
        s=todo.popleft()
        for w in levers:
            if all(legal(v,r) for v,r in zip(s,w)):
                u=tuple(v^(1<<(r-1)) if r else v for v,r in zip(s,w))
                if u not in dist:
                    dist[u]=dist[s]+1; todo.append(u)
    return dist

for n in range(1,9):
    trace=[k^(k>>1) for k in range(1<<n)]
    gray={tuple(sorted(pair)) for pair in zip(trace,trace[1:])}
    allowed={tuple(sorted((s,s^(1<<(r-1))))) for s in trace for r in range(1,n+1) if legal(s,r)}
    assert gray==allowed
    print(n,"rings,",len(allowed),"edges; symmetric difference",len(gray^allowed))
a=closure((0,0),[(1,1)])
b=closure((0,0),[(1,0),(0,1)])
assert set(a)=={(0,0),(1,1)} and len(b)==4
print("coupled",a,"independent",b)
