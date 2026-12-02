from collections import Counter
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
import csv,sys
s=Path(sys.argv[1])
seq=[1]
while len(seq)<20: seq=seq+seq+[2*seq[-1]]
counts=Counter()
for row in csv.DictReader((s/'evidence/grid.csv').open()):
    d,c=map(int,(row['deadline'],row['cost']))
    name=row['distribution']
    pmf=[(int(x['time']),F(x['probability'])) for x in csv.DictReader((s/'examples'/f'{name}.csv').open())]
    def prob(caps):
        @lru_cache(None)
        def go(t,i):
            if t>=d: return F(0)
            k=caps[i]
            return sum(w*(1 if n<=min(k,d-t) else go(t+k+c,i+1)) for n,w in pmf)
        return go(0,0)
    values=[prob([n]*(d+1)) for n in range(1,d+1)]
    best=max(values)
    by={'never':values[-1],'fixed':prob([4]*(d+1)),'luby':prob([2*k for k in seq]),'fixed_oracle':best}
    assert all(F(row[k])==v for k,v in by.items())
    assert tuple(map(int,row['best_cuts'].split('|')))==tuple(i+1 for i,v in enumerate(values) if v==best)
    counts[(name,(by['luby']>by['never'])-(by['luby']<by['never']))]+=1
print('Checked',sum(counts.values()),'source rows, all exact values and tied cuts. Luby vs never:',sorted(counts.items()))
