"""Independent shortest-turn check: directed segments + rational event sorting.

The transition generator receives only JSON track geometry. It never calls
engine.js or uses the checked action sequence for pruning.
"""
from collections import deque
from fractions import Fraction
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import subprocess

DIR = Path(__file__).resolve().parent
tracks = json.loads(subprocess.check_output(["node","-e","console.log(JSON.stringify(require('./tracks')))"],cwd=DIR))
certs = json.loads((DIR/"evidence/optimal.json").read_text())

def times(track, allowed=None):
    # Twice-grid integer coordinates. A valid live position is even on both
    # axes; every wall lies on an odd axis, so collinear travel is impossible.
    edges = []
    ring = [[round(2*v) for v in p] for p in track["polygon"]]
    for a,b in zip(ring,ring[1:]+ring[:1]):
        dim=int(a[1]==b[1])
        edges.append((dim,a[dim],*sorted((a[1-dim],b[1-dim])),0,-1,""))
    for i,ribbons in enumerate(track["stages"]):
        for g in ribbons:
            if i==0 and allowed and allowed!=g["lock"]:
                continue
            edges.append((int(g["axis"]=="y"),round(2*g["at"]),round(2*g["lo"]),round(2*g["hi"]),g["dir"],i,g["lock"]))
    @lru_cache(maxsize=None)
    def events(x,y,u,v):
        p=(2*x,2*y); d=(2*u,2*v)
        hits=[]
        for axis,at,lo,hi,direction,index,lock in edges:
            if not d[axis] or (direction and d[axis]*direction<=0):
                continue
            n,den=at-p[axis],d[axis]
            if den<0: n,den=-n,-den
            if not 0<n<=den: continue
            q=p[1-axis]*den+n*d[1-axis]
            if (lo*den<=q<=hi*den if index==-1 else lo*den<q<hi*den):
                hits.append((Fraction(n,den),index,lock))
        return sorted(hits)
    start=(*track["start"],0,0,0,"")
    queue=deque([start]);visited={start}; depth=0
    while queue:
        depth+=1
        for _ in range(len(queue)):
            x,y,u,v,passed,lock=queue.popleft()
            xs=[0] if lock=="X" else [-1,0,1]
            ys=[0] if lock=="Y" else [-1,0,1]
            for a,b in product(xs,ys):
                dx,dy=u+a,v+b
                gate=passed;newlock=""
                for _,idx,axis in events(x,y,dx,dy):
                    if idx==-1: break
                    if idx!=gate:continue
                    gate+=1;newlock=axis
                    if gate==len(track["stages"]):return depth
                else:
                    state=(x+dx,y+dy,dx,dy,gate,newlock)
                    if state not in visited:
                        queue.append(state);visited.add(state)
    return None

if __name__=="__main__":
    for t,cert in zip(tracks,certs["certificates"]):
        result=times(t)
        assert result==cert["turns"]
        print(t["id"],result)
    for path in certs["alternatives"]:
        result=times(tracks[1],path["gate"])
        assert result==path["minimum"]
        print("split via",path["gate"],result)
