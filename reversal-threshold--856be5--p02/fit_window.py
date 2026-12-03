"""Hold the simulated presentations fixed while changing the analysis window."""
import argparse
import csv
import sys
from collections import Counter
from math import isfinite, sqrt
import numpy as np
from staircase import Design, Likelihood, simulate


def experiment(threshold, n):
    if not 1 <= n <= 10000 or not isfinite(threshold):
        raise ValueError('require finite threshold and 1..10000 repetitions')
    design = Design(trials=40, threshold=threshold)
    trials = [simulate(design,20263902+i) for i in range(n)]
    for lo,hi in [(0.,8.),(-2.,10.),(-4.,12.)]:
        model = Likelihood(design,design.slope)
        model.grid = np.linspace(lo,hi,round((hi-lo)/0.01)+1)
        states = Counter()
        errors = []
        for seq in trials:
            value, status, profile = model.fit(seq)
            states[status] += 1
            if value is not None:
                errors.append(value - threshold)
        yield dict(search_low=lo, search_high=hi, presented_low=design.low, presented_high=design.high,
                   replicates=n, resolved=len(errors), tied=states['tied'], lower=states['lower'],
                   upper=states['upper'], mean_error=np.mean(errors) if errors else None,
                   rmse=sqrt(np.mean(np.square(errors))) if errors else None)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--threshold',type=float,default=7.5)
    p.add_argument('--repeats',type=int,default=300)
    args=p.parse_args()
    try:
        rows=list(experiment(args.threshold,args.repeats))
    except ValueError as exc:
        p.error(str(exc))
    writer=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
