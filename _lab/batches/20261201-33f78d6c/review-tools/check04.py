import csv,gzip,math,random,statistics,sys
from collections import defaultdict
from pathlib import Path
from strata_draw import SIZES, pilot_draw

out=Path(sys.argv[1])
bins=defaultdict(list)
with gzip.open(out/'draws.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        bins[tuple(r[k] for k in ('outcome','labels','budget','method'))].append((float(r['estimate'])-float(r['truth']))**2/float(r['exact_srs_mse']))
for r in csv.DictReader((out/'summary.csv').open()):
    sample=bins[tuple(r[k] for k in ('outcome','labels','budget','method'))]
    mse=statistics.mean(sample)
    se=statistics.stdev(sample)/math.sqrt(len(sample))
    assert math.isclose(mse,float(r['ratio']),rel_tol=1e-13) and math.isclose(se,float(r['ratio_mcse']),rel_tol=1e-13)
print('all 48 saved squared-error ratios and Monte Carlo SEs reproduced from individual draws')
groups=[[-1.,1.]*(size//2) for size in SIZES]
rng=random.Random(16384)
budget=48
reps=5000
baseline=(1/budget-1/sum(SIZES))*statistics.variance([v for group in groups for v in group])
ratios=[pilot_draw(groups,budget,rng)[0]**2/baseline for _ in range(reps)]
ratio=statistics.mean(ratios)
mcse=statistics.stdev(ratios)/math.sqrt(reps)
print('homogeneous balanced +1/-1 strata',budget,reps,ratio,mcse,'approximate 95% interval',(ratio-1.96*mcse,ratio+1.96*mcse))
assert ratio-1.96*mcse>1
