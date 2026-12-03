"""Bounded hand-constructed witnesses; no protocol implementation."""
from fractions import Fraction as Q
from itertools import permutations
bounds=[Q(0),Q(1,3),Q(2,3),Q(1)]
whole=list(zip(bounds,bounds[1:]))
q=Q(1,6)
trim=[(Q(0),q),*whole[1:]]
tail=[(q,Q(2,9)),(Q(2,9),Q(5,18)),(Q(5,18),Q(1,3))]
def value(d,bundle):
    return sum(v*max(0,min(r,y)-max(l,x)) for v,(l,r) in zip(d,whole) for x,y in bundle)
def check(d,bundles):
    spans=sorted((l,r) for p in bundles for l,r in p if l<r)
    assert spans[0][0]==0 and spans[-1][1]==1 and all(r==x for (_,r),(x,_) in zip(spans,spans[1:]))
    m=[[value(row,p) for p in bundles] for row in d]
    assert all(row[i]==max(row) for i,row in enumerate(m)),m
    return [[str(x) for x in row] for row in m]
a=[1,1,1]; b=[6,3,1]
for c,main,case in [([6,1,1],[2,1,0],"C takes trimmed"),([0,8,1],[2,0,1],"B takes trimmed, C values residue zero")]:
    for order in permutations(range(3)):
        m=check([a,b,c],[[trim[p],tail[t]] for p,t in zip(main,order)])
    print(case,"six admissible trimming assignments",m)
for order in permutations(range(3)):
    m=check([a]*3,[[whole[i]] for i in order])
print("all-three tie six allocations",m)
b_near=[Q(10001,10000),1,0]
print("treating a near-tie as equal makes B envy C by",value(b_near,[whole[0]])-value(b_near,[whole[1]]))
