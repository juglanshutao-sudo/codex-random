import json, subprocess,random
from collections import defaultdict,Counter
from fractions import Fraction as F
def rsd(rows):
    n=len(rows);result=[[F(0)]*n for _ in rows];state={((1<<n)-1,(1<<n)-1):F(1)}
    for k in range(n,0,-1):
        nxt=defaultdict(F)
        for (people,seats),mass in state.items():
            for i,rank in enumerate(rows):
                if not people>>i&1:continue
                j=next(ord(s)-65 for s in rank if seats>>(ord(s)-65)&1)
                nxt[people^(1<<i),seats^(1<<j)]+=mass/k;result[i][j]+=mass/k
        state=nxt
    return result
def ps(rows):
    n=len(rows);seats=set(rows[0]);left={j:F(1) for j in seats};time=F(0);expires={}
    while seats:
        demand=Counter(next(j for j in rank if j in seats) for rank in rows)
        dt=min(left[j]/rate for j,rate in demand.items());time+=dt
        for j,rate in demand.items():
            left[j]-=dt*rate
            if left[j]==0:expires[j]=time;seats.remove(j)
    return [[max(expires[j] for j in rank[:k+1]) for k in range(n)] for rank in rows]
original="BGADECF GABCFED EFDACGB CDBEAGF ECFBDGA CGBDAEF DCEFGBA".split()
txt=subprocess.check_output(['python','draw.py',*original],text=True)
assert any(l.split()==['1','169/1008','4063/5040','0','0','0','1/120','1/56'] for l in txt.splitlines())
print('7-seat row fields:',next(l for l in txt.splitlines() if '169/1008' in l))
rng=random.Random(482)
for n in [4,5,7]:
    counts=Counter()
    for t in range(20):
        rows=[''.join(rng.sample('ABCDEFG'[:n],n)) for _ in range(n)]
        result=json.loads(subprocess.check_output(['python','draw.py',*rows,'--json']))
        R=rsd(rows);C=ps(rows)
        D=[[C[i][k]-sum(R[i][ord(j)-65] for j in r[:k+1]) for k in range(n)] for i,r in enumerate(rows)]
        assert D==[list(map(F,r)) for r in result['comparison']['ps_minus_rsd_by_cutoff']]
        signs={int(x>0)-int(x<0) for r in D for x in r}
        name='incomparable' if {-1,1}<=signs else 'ps_dominates' if 1 in signs else 'rsd_dominates' if -1 in signs else 'equal'
        assert result['comparison']['relation']==name;counts[name]+=1
    print(n,counts)
