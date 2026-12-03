"""Small exact-arithmetic experiment before implementing the press."""
from fractions import Fraction as F
from itertools import combinations

cases = {
    "single": [(10,90),(90,10)],
    "triple": [(10,90),(50,50),(90,10)],
    "disjoint_at_same_x": [(0,20),(20,0),(60,90),(90,60)],
    "parallel": [(0,30),(20,50)],
}
for name, lines in cases.items():
    events = {}
    for (i,(a,b)),(j,(c,d)) in combinations(enumerate(lines),2):
        denom = (b-a)-(d-c)
        if denom:
            x=F(c-a,denom)
            if 0<x<1:
                events.setdefault(x,[]).append((i,j))
    xs = [0,*sorted(events),1]
    orders=[]
    for left,right in zip(xs,xs[1:]):
        x = (left+right)*F(1,2)
        orders.append(sorted(range(len(lines)),key=lambda i: lines[i][0]*(1-x)+lines[i][1]*x))
    print(name, lines, 'crossings:', [(str(x),v) for x,v in events.items()], 'open-slab orders:', orders)
    if name=='triple': assert orders==[[0,1,2],[2,1,0]] and len(events[F(1,2)])==3
    if name=='disjoint_at_same_x': assert orders[-1]==[1,0,3,2]
