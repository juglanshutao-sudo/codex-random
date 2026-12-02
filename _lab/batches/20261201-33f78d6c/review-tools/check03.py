import csv, gzip, sys
from pathlib import Path
from statistics import mean
from collections import defaultdict
from clock_orchard import fit, truth, QUERIES, ANCHORS, error_metrics
out=Path(sys.argv[1])
queries=list(csv.DictReader((out/'queries.csv').open()))
trials=list(csv.DictReader((out/'trials.csv').open()))
anchors=defaultdict(list)
with gzip.open(out/'anchors.csv.gz','rt') as f:
    for r in csv.DictReader(f): anchors[(r['seed'],r['condition'])].append((float(r['a_s']),float(r['observed_b_s'])))
max_error=0
for r in trials:
    prediction=lambda x:float(r['b_at_zero_s'])+float(r['slope'])*x
    recomputed=1000*mean(abs(float(q['true_b_s'])-prediction(float(q['a_s']))) for q in queries)
    max_error=max(max_error,abs(recomputed-float(r['mae_ms'])))
    assert len(anchors[(r['seed'],r['condition'])])==40
assert max_error<1e-8
offset=([.05,-.05,0,0,.05,-.05,0,.05,-.05,0])*2
offset+=offset[::-1]
assert offset.count(0)==16 and offset.count(.05)==12 and offset.count(-.05)==12
print('maximum difference in saved MAE across 384 trials, milliseconds',max_error)
for m in ('ols','ts'):
    result=error_metrics(fit([(t,truth(t)+d) for t,d in zip(ANCHORS,offset)],m))
    print('24 symmetrically perturbed anchors',m,result)
    assert result['mae_ms']<1e-8
