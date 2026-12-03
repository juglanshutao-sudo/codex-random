"""Independent replay of the frozen seed and action witnesses; no JS engine import."""
import json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
DIR=[[( -1,-1),(0,-1),(1,0),(0,1),(-1,1),(-1,0)],
     [(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,0)]]
def witness(row):
    seed=row['seed']
    r=seed*2654435761%2**32
    def pick(n):
        nonlocal r
        r=(1664525*r+1013904223)%2**32
        return r*n//2**32
    home=(1,3)
    marks=[(2+pick(3),pick(2)),(5+pick(2),2+pick(2)),home]
    sources=[(center,(pick(6)+i)%6,pick(8)) for i,center in enumerate([(2,2),(4,1),(5,3),(3,3),(1,1)])]
    x,y=home;alt=7;mark=0
    for t,move in enumerate(row['route']):
        if move<6:
            dx,dy=DIR[y%2][move];x+=dx;y+=dy
            assert x in range(7) and y in range(5)
            alt-=1
            if (x,y)==marks[mark]:mark+=1
        else:
            gains=[]
            for (cx,cy),direction,phase in sources:
                tick=(phase+t)%8
                dx,dy=DIR[cy%2][direction]
                if 3<=tick<=5 and 0<=cx+dx<7 and 0<=cy+dy<5:cx,cy=cx+dx,cy+dy
                if (cx,cy)==(x,y):gains.append([1,2,3,3,2,1,0,0][tick])
            alt=min(10,alt+(max(gains,default=0) or -1))
        if t<len(row['route'])-1:assert alt>0 and mark<3
    assert mark==3 and alt>=0 and t+1==row['turns']<=28
rows=json.loads((ROOT/'evidence/v0-courses.json').read_text())
assert [r['seed'] for r in rows]==list(range(1,97))
for row in rows:witness(row)
print('Independent coordinate replay:',len(rows),'wins; turn histogram',sorted(Counter(r['turns'] for r in rows).items()))
print('Distinct action witnesses',len({tuple(r['route']) for r in rows}),'; required orbit counts', sorted(Counter(r['circles'] for r in rows).items()))

