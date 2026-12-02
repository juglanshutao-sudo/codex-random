"""V0: isolate time split and fixed-grid truncation before model fitting."""
import csv
import json
from pathlib import Path
from scipy.stats import poisson, skellam

rows = list(csv.DictReader((Path(__file__).parent / 'data/matches.csv').open()))
train = [r for r in rows if r['date'] < '2023-08-01']
test = [r for r in rows if r['date'] >= '2023-08-01']
def teams(matches):
    return {r[side] for r in matches for side in ('home', 'away')}
print(json.dumps(dict(training=len(train), held_out=len(test),
                      train_last=max(r['date'] for r in train),
                      test_first=min(r['date'] for r in test),
                      cold=sorted(teams(test)-teams(train)),
                      stress_rates=[4.5, 1.25],
                      stress_missing_outside_0_to_5=1-poisson.cdf(5,4.5)*poisson.cdf(5,1.25),
                      stress_full_home_win=skellam.sf(0,4.5,1.25)), indent=2))
