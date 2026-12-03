from functools import lru_cache
from collections import Counter
from itertools import product
radix=(2,3,3)
prizes=(1,2,3)
def transfer(wheels,start):
    v=list(wheels)
    gain=0
    for j in range(start,len(v)):
        v[j]+=1
        if v[j]<radix[j]:
            return tuple(v),gain,False
        v[j]=0
        gain+=prizes[j]
    return tuple(v),gain,True
@lru_cache(None)
def best(wheels,ban,me,other):
    return max(v for _,v in choices(wheels,ban,me,other))
def choices(wheels,ban,me,other):
    for j in range(3):
        if j==ban:continue
        w,g,done=transfer(wheels,j)
        for lock in [-1]+(list(range(3)) if me and not done else []):
            yield (j,lock),g if done else g-best(w,lock,other,me and lock==-1)
for initial in [(0,0,0),(0,1,0),(1,1,0),(1,1,1),(0,1,1),(1,0,0)]:
    moves=list(choices(initial,-1,True,True))
    print(initial,'values',dict(moves))
print('reachable evaluator states',best.cache_info())
