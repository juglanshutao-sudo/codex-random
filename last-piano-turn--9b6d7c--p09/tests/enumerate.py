"""Independent oracle. Enumerate the four sides of each empty 2×2 square."""
from collections import deque
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
DIR = [(0,-1,"U"),(1,0,"R"),(0,1,"D"),(-1,0,"L")]

def graph(rows):
    floor = {(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c=="."}
    nodes = {(a,(a[0]+dx,a[1]+dy)) for a in floor for dx,dy,_ in DIR if (a[0]+dx,a[1]+dy) in floor}
    edges = {s:{} for s in nodes}
    for s in nodes:
        for dx,dy,label in DIR:
            translated=tuple((x+dx,y+dy) for x,y in s)
            if translated in nodes:
                edges[s][label]=translated
    for x,y in floor:
        square=[(x,y),(x+1,y),(x+1,y+1),(x,y+1)]
        if set(square)<=floor:
            for i,p in enumerate(square):
                prev,nxt=square[i-1],square[(i+1)%4]
                # At top-left, east to south is clockwise (screen y grows down).
                for a,b,label in [(nxt,prev,"+"),(prev,nxt,"-")]:
                    edges[p,a]["T"+label]=(p,b)
                    edges[a,p]["K"+label]=(b,p)
    return edges

def paths(edges,start):
    found={start:[]}; queue=deque([start])
    while queue:
        s=queue.popleft()
        for act,t in edges[s].items():
            if t not in found:
                found[t]=found[s]+[act]; queue.append(t)
    return found

def load():
    return json.loads((ROOT/'src/levels.js').read_text().removeprefix('const LEVELS = ').strip().removesuffix(';'))

def enumerate_all():
    summary=[]
    for l in load():
        s=tuple(map(tuple,l['start'])); g=tuple(map(tuple,l['goal']))
        edges=graph(l['rows']); reach=paths(edges,s)
        moves=reach[g]
        state=s
        for a in moves: state=edges[state][a]
        assert state==g and g!=g[::-1]
        summary.append(dict(id=l['id'],states=len(edges),reachable=len(reach),edges=sum(map(len,edges.values())),shortest=len(moves),moves=moves))
    return summary

if __name__=='__main__':
    print(json.dumps(enumerate_all(),indent=2))
