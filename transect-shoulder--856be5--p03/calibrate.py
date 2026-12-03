"""Centerline double-observer calibration for the single-observer density estimate."""
import argparse
import csv
import math
import sys
import numpy as np
from model import Survey, fit, simulate


def repetitions(n, count, common):
    for seed in range(n):
        first, second = np.random.SeedSequence([83510,seed]).spawn(2)
        rng = np.random.default_rng(first)
        available = rng.random(count) < common
        # Observers are independent conditional on availability. Overall A=.65.
        a = available & (rng.random(count) < .65/common)
        b = available & (rng.random(count) < .75)
        nb = int(b.sum())
        overlap = int((a & b).sum())
        g = overlap/nb if nb else None
        x, y, probabilities, detections = simulate(Survey(80,100,30,50,.65),np.random.default_rng(second))
        single = fit(abs(y[detections]),80,100)['corrected_per_km2']
        yield dict(seed=seed,shared_availability=common,n_b=nb,n_both=overlap,
                   estimated_g0=g,single=single,calibrated=single/g if g and single is not None else None)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--replicates',type=int,default=300)
    p.add_argument('--calibration-size',type=int,default=160)
    args=p.parse_args()
    if not 1 <= args.replicates <= 10000 or not 1 <= args.calibration_size <= 100000:
        p.error('replicates must be 1..10000 and calibration size 1..100000')
    records=[r for common in (1.,.8) for r in repetitions(args.replicates,args.calibration_size,common)]
    w=csv.DictWriter(sys.stdout,fieldnames=records[0],lineterminator='\n');w.writeheader();w.writerows(records)
