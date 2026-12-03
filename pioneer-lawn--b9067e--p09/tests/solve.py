"""Independent bounded beam search using coordinate pairs. Does not import the JS reducer."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def point(c): return (ord(c[0])-65,int(c[1])-1)
def packed(p): return 9*p[1]+p[0]
def dist(p,q): return abs(p[0]-q[0])+abs(p[1]-q[1])
def around(p,steps,blocked):
    for n in steps:
        for dx,dy in ((n,0),(0,n),(-n,0),(0,-n)):
            q=(p[0]+dx,p[1]+dy)
            if 0<=q[0]<9 and 0<=q[1]<7 and q not in blocked: yield q
def search(level):
    gates=[[point(c) for c in pair] for pair in level['hoops']]
    balls=tuple(map(point,level['balls']))
    frontier=[(balls,0,0,[])]
    seen={(balls,0,0)}
    for depth in range(26):
        next_layer=[]
        for balls,score,mask,history in frontier:
            entry,depart=gates[score]
            moves=[]
            if balls[0]==entry and depart not in balls[1:]:
                moves.append(((depart,*balls[1:]),score+1,0,[{'kind':'gate'}]))
            for i in range(1,4):
                if mask&(1<<i) or dist(balls[0],balls[i])>2: continue
                occupied=[balls[k] for k in range(1,4) if k!=i]
                for blue in around(balls[i],[1],occupied):
                    for other in around(balls[i],[1,3],occupied+[blue]):
                        new=list(balls);new[0],new[i]=blue,other
                        moves.append((tuple(new),score,mask|(1<<i),[{'kind':'hit','ball':i},{'kind':'split','blue':packed(blue),'other':packed(other)}]))
            for pos,count,dead,actions in moves:
                key=(pos,count,dead)
                if key in seen: continue
                seen.add(key)
                route=history+actions
                if count==len(gates): return route
                entry,exit_point=gates[count]
                potential=min((dist(pos[0],pos[i])+dist(pos[i],entry) for i in range(1,4) if not dead&(1<<i)),default=30)
                merit=100*count-4*dist(pos[0],entry)-potential-min(dist(p,exit_point) for p in pos[1:])
                next_layer.append((merit,pos,count,dead,route))
        next_layer.sort(key=lambda item:-item[0])
        frontier=[item[1:] for item in next_layer[:300]]
    raise RuntimeError('No solution found in bounded search')
if __name__=='__main__':
    levels=json.loads((ROOT/'levels.json').read_text())
    json.dump([search(level) for level in levels],sys.stdout,indent=2)
    print()
