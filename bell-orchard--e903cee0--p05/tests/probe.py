from collections import defaultdict
from itertools import product
from time import perf_counter
# (direct pitch, echo pitch, echo interval, minimum repeat interval)
BELLS=[(0,2,2,3),(1,0,1,2),(0,1,2,2)]
def sound(s):
    score=[[0]*len(s) for _ in range(3)]
    last={}
    for t,b in enumerate(s):
        if b<0: continue
        p,q,d,c=BELLS[b]
        if t+d>=len(s) or t-last.get(b,-9)<c: return
        last[b]=t
        score[p][t]+=1
        score[q][t+d]+=1
    return tuple(tuple(row) for row in score)
def fill(goal, s, partial):
    t=len(s); n=len(goal[0])
    if t==n: return [s] if sound(s)==goal else []
    res=[]
    for b in range(-1,len(BELLS)):
        if t in partial and b!=partial[t]: continue
        u=s+(b,)
        score=sound(u+(-1,)*(n-t-1))
        if score and all(score[p][t]==goal[p][t] for p in range(3)) and all(a<=g for row,ends in zip(score,goal) for a,g in zip(row,ends)):
            res.extend(fill(goal,u,partial))
    return res
for n in [5,6,7]:
    start=perf_counter()
    goals=defaultdict(list)
    for s in product(range(-1,3),repeat=n):
        goal=sound(s)
        if goal: goals[goal].append(s)
    for g,ss in goals.items():
        assert sorted(ss)==sorted(fill(g,(),{}))
        known={0:ss[0][0]}
        assert [s for s in sorted(ss) if s[0]==known[0]]==sorted(fill(g,(),known))
    print(f'{n} beats: {len(goals)} scores, {sum(map(len,goals.values()))} legal schedules; unrestricted + locked-slot queries all matched ({perf_counter()-start:.2f}s)')
