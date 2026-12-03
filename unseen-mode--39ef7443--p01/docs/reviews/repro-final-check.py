"""Check the sensitivity grid from raw trial records independently of the project."""
from collections import defaultdict
import csv
import gzip
import math
from pathlib import Path
import sys

root = Path(sys.argv[1])
groups = defaultdict(list)
for scope in ('study', 'weak-mode'):
    with gzip.open(root/scope/'trials.csv.gz','rt') as f:
        for row in csv.DictReader(f):
            if row['arm']!='direct':
                groups[scope, row['cell'], row['arm']].append(row)
checked = 0
with gzip.open(root/'threshold-audit'/'audit.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        key = row['archive'], row['cell'], row['arm']
        p,d,n = (float(row[k]) for k in ('p','d','n'))
        tail = .5*math.erfc(d/(2*math.sqrt(2)))
        truth = ((1-p)*tail+p*(1-tail) if row['observable']=='region'
                 else .5*(1+math.exp(-2*math.pi**2/d**2)))
        ecut,mcut = (float(row[k]) for k in ('error_cut','ess_cut'))
        kcut = min(.7,1-1/math.log10(n))
        raw = groups[key]
        known = [bool(r['k']) and math.isfinite(float(r['k'])) for r in raw]
        passed = [kn and float(r['k'])<kcut and float(r['ess'])>=mcut for kn,r in zip(known,raw)]
        bad = [abs(float(r[row['method']+'_'+row['observable']])-truth)>ecut for r in raw]
        no = [int(r['latent'])==0 for r in raw]
        counts = {
            'bad':(sum(bad),len(raw)), 'indeterminate':(len(raw)-sum(known),len(raw)),
            'pass':(sum(passed),len(raw)), 'silent':(sum(b and v for b,v in zip(bad,passed)),len(raw)),
            'bad_pass':(sum(b and v for b,v in zip(bad,passed)),sum(passed)),
            'bad_nohit':(sum(b and v for b,v in zip(bad,no)),sum(no)),
            'bad_hit':(sum(b and not v for b,v in zip(bad,no)),len(raw)-sum(no)),
            'sensitivity':(sum(b and kn and not v for b,kn,v in zip(bad,known,passed)),sum(bad))}
        for stat,(num,den) in counts.items():
            assert (num,den)==(int(row[stat+'_num']),int(row[stat+'_den'])),(key,stat)
        if key==('weak-mode','1000','base') and row['method']=='raw' and row['observable']=='region' and mcut==.5 and ecut in (.01,.075):
            print('weak-mode ESS=.50 cutoff',ecut,'silent/nohit/sampled',counts['silent'],counts['bad_nohit'],counts['bad_hit'])
        checked += 1
assert checked==16704
print('16,704 threshold configurations; independently matched 133,632 pairs of counts and denominators')
