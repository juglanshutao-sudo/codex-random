"""Independent finite unit matching against all distinct integer tables."""
from itertools import permutations
from pathlib import Path
from random import Random
import sys
sys.path.insert(0,str(Path.cwd()))
from freight import analyze

def check(c,a,b):
    sources=[i for i,s in enumerate(a) for _ in range(s)]
    targets=[j for j,d in enumerate(b) for _ in range(d)]
    def table(perm):
        x=[0]*(len(a)*len(b))
        for i,j in zip(sources,perm):
            x[i*len(b)+j]+=1
        return tuple(x)
    tables={table(p) for p in permutations(targets)}
    flat=sum((list(row) for row in c),[])
    cost=lambda x:sum(v*t for v,t in zip(flat,x))
    values=list(map(cost,tables))
    result=analyze(c,a,b)
    assert result['northwest']['cost']==cost(table(targets))
    assert (result['optimum']['cost'],result['optimum']['equal_best_tables'],result['feasible_tables'])==(
        min(values),values.count(min(values)),len(values))
    return result

rng=Random(2673)
n=0
for mass in range(8):
    for _ in range(24):
        a,b=[0]*rng.randint(1,4),[0]*rng.randint(1,4)
        for k in range(mass):
            a[rng.randrange(len(a))]+=1
            b[rng.randrange(len(b))]+=1
        c=[[rng.randint(-3,3) for _ in b] for _ in a]
        check(c,a,b)
        n+=1
print('Exact permutation/unique-table oracle:',n,'cases, mass 0..7, signed costs and ties')
c=[[2 if i==j else -1 if j==(i+1)%4 else 10 for j in range(4)] for i in range(4)]
r=check(c,[1]*4,[1]*4)
print('New 4-cycle negative control:',c,'NW',r['northwest']['cost'],'min',r['optimum']['cost'],
      'strict rectangles',r['improving_rectangles'],'dual',r['dual']['value'])
assert (r['gap'],r['improving_rectangles'])==(12,[])
res=analyze([[99]*4 for _ in range(4)],[3]*4,[3]*4)
print('4x4 mass12 equal costs:',res['feasible_tables'],'equal minima',res['optimum']['equal_best_tables'])
assert res['optimum']['equal_best_tables']==res['feasible_tables']
