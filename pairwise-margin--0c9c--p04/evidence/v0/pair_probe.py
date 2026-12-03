from itertools import permutations
from collections import Counter
# exhaustive enumeration for a small fixed margin triplet, before solver implementation
real = (0,0,0,1,1,2)
pred = (0,0,1,1,2,2)
tables = {tuple(Counter(zip(real,s))[i,j] for i in range(3) for j in range(3)) for s in set(permutations(pred))}
for name,ok in [('margins',lambda t:True),('forbid 0->2',lambda t:t[2]==0),('audit (1,1)=1',lambda t:t[2]==0 and t[4]==1)]:
    ts=[t for t in tables if ok(t)]
    trace=[t[0]+t[4]+t[8] for t in ts]
    print(name,len(ts),min(trace),max(trace), sorted(set(trace)),sep=';')
