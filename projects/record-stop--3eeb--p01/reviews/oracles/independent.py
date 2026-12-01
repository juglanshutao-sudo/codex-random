from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations
import csv, json, subprocess, sys

profiles={'A':(3,3,3,3),'B':(6,3,2,1),'C':(1,2,3,6)}
orders={'uniform':(1,1,1,1),'high_early':(1,2,3,4),'low_early':(4,3,2,1)}
rows=list(csv.DictReader(open('evidence/exact.csv')))
nchecks=0
for profile, counts in profiles.items():
    ranks=[j for j,c in enumerate(counts) for _ in range(c)]
    top=max(ranks)
    for order, weights in orders.items():
        mass={frozenset(): F(1)}
        for skip in range(12 if order=='uniform' else 5):
            totals=Counter()
            nxt=defaultdict(F)
            for obs,p in mass.items():
                remaining=[i for i in range(len(ranks)) if i not in obs]
                threshold=max(obs,default=-1)
                seenrank=ranks[threshold] if obs else -1
                for rule,eligible in [('strict',[i for i in remaining if ranks[i]>seenrank]),('weak',[i for i in remaining if ranks[i]>=seenrank]),('random',[i for i in remaining if i>threshold])]:
                    den=sum(weights[ranks[i]] for i in eligible)
                    if den: totals[rule]+=p*F(sum(weights[top] for i in eligible if ranks[i]==top),den)
                den=sum(weights[ranks[i]] for i in remaining)
                for i in remaining:
                    nxt[obs|{i}]+=p*F(weights[ranks[i]],den)
            for row in rows:
                if (row['profile'],row['order'],int(row['skip']))==(profile,order,skip):
                    assert totals[row['policy']]==F(row['success_fraction']),row
                    nchecks+=1
            mass=nxt
print('prefix-subset / first-eligible oracle:',nchecks,'exact fractions match')
tr=list(csv.DictReader(open('evidence/trials.csv')))
hist=list(csv.DictReader(open('evidence/paired.csv')))
for t,h in zip(tr,hist,strict=True):
    ctr=Counter(map(int,t['outcome_masks_in_trial_order']))
    assert sum(ctr.values())==2500 and [ctr[i] for i in range(8)]==[int(h['mask'+str(i)]) for i in range(8)]
print('36 paired seeds /',sum(len(t['outcome_masks_in_trial_order']) for t in tr),'masks agree')
for args in [['--counts','1,0','--skip','1'],['--counts','1','--weights','1,2','--skip','0'],['--counts','1','--skip','1'],['--counts','bogus','--skip','0']]:
    p=subprocess.run([sys.executable,'secretary.py',*args],capture_output=True,text=True)
    assert p.returncode==2 and 'Traceback' not in p.stderr
print('4 CLI invalid inputs: exit 2 without traceback')
