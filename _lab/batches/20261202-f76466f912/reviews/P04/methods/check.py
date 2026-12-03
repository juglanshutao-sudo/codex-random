"""Run python check.py <project>. Writes scratch output only."""
import csv,itertools,sys,subprocess,tempfile
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from study import population,estimates
from mirror import summarize
print('all directly observed C',estimates([(10,c) for c in (1,1,3,3)]))
for t in [2**53+1,2**53+2]:
    print('two identical times',t,'observed midpoint',summarize([(t,'C')]*2)['observed_median_midpoint'])
with (root/'evidence/study/population.csv').open() as stream:rows=list(csv.DictReader(stream))
cnt=support=0
for (ev,cen,w),group in itertools.groupby(rows,key=lambda row:(row['event'],row['censor'],int(row['width']))):
    marginals=[]
    for mode,rows_ in itertools.groupby(group,key=lambda r:r['mode']):
        pairs=population(ev,cen,w,mode);marginals.append([Counter(x[i] for x in pairs) for i in (0,1)])
        mass=F(1)
        for row in rows_:
            t=int(row['time'])
            nr=sum(ti>t and ci>=t for ti,ci in pairs)
            cc=sum(ci==t and ti>t for ti,ci in pairs)
            if nr:mass*=1-F(cc,nr)
            G=F(sum(ci>t for ti,ci in pairs),len(pairs))
            assert mass==F(row['G']) and G==F(row['G_truth']) and nr==int(row['censor_risk'])
            if mode=='independent' and nr:assert mass==G;support+=1
            cnt+=1
    assert all(m==marginals[0] for m in marginals)
print('distinct fixed-margin scenarios checked',cnt,'population time rows and',support,'supported independent equality checks')
