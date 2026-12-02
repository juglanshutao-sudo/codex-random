"""Independent trace(A_t^3)/3 oracle with face-frequency vectors."""
from collections import Counter, defaultdict
from itertools import combinations,combinations_with_replacement
import sys, math
import numpy as np
sys.path.insert(0, sys.argv[1])
import atlas
def calculate(d,M,S,unique):
    gen=combinations if unique else combinations_with_replacement
    faces=[xs for xs in gen(range(M),d) if sum(xs)+d==S]
    freq=np.array([[x.count(i) for i in range(M)] for x in faces],dtype='int64').reshape((-1,M))
    kernel=np.sign(np.subtract.outer(np.arange(M),np.arange(M)))
    diff=freq@kernel@freq.T
    remain=0; hist={}
    for t in reversed(sorted(set(diff[diff>0]))):
        adj=(diff>=t).astype('int64')
        times3=int(np.einsum('ij,ji->',adj@adj,adj))
        assert times3%3==0
        delta=times3//3-remain
        if delta:hist[str(t)]=delta
        remain=times3//3
    return len(faces),hist
count=0
cases=[(d,M,d*(M+1)//2,r) for d in (4,5,6) for M in (6,8,10) for r in (False,True)]
# Outside the registered caps and intentionally away from the central budget.
cases.extend((d,13,S,True) for d in (2,3,4,5,6) for S in (15,21,27,31,35))
cases.extend((3,7,S,False) for S in range(3,22))
for d,M,S,r in cases:
    n,h=calculate(d,M,S,r); a=atlas.solve(d,M,S,r)
    assert n==a['feasible_dice'] and h==a['cycle_histogram'],(d,M,S,r)
    if (d,M,S,r) in [(4,13,27,True),(6,13,35,True),(6,6,21,False)]: print('independent census',d,M,S,r,n,h)
    count+=1
print('trace agrees with solve for',count,'budgets,',count-18,'off-grid')
dual=atlas.solve(2,3,10,True)['complement'];print('unreachable input dual',dual)
try: atlas.solve(dual['sides'],3,dual['sum'],True)
except ValueError as e:print('public solve rejects reported dual',str(e))
