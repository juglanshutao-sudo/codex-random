"""Estimate a persistence model using separate historical batches, then price a new plan."""
import csv
from functools import lru_cache
import random
from statistics import mean
import sys

from relay import expected, plan_batch, sample_batch


def estimate(history):
    # Jeffreys smoothing for marginal and both transition probabilities;
    # never count a transition between the ends of independent batches.
    total = sum(map(len, history))
    rate = (sum(line.count('1') for line in history) + .5) / (total + 1)
    changes = [[.5, .5], [.5, .5]]
    for line in history:
        for left, right in zip(line, line[1:]):
            changes[int(left)][int(right)] += 1
    rho = max(0., 1 - changes[0][1]/sum(changes[0]) - changes[1][0]/sum(changes[1]))
    return rate, rho


@lru_cache(maxsize=256)
def plan(p, rho):
    return plan_batch(193, 32, p, rho)


def results():
    for rate, rho in ((.02,.90),(.05,.75),(.10,.40),(.05,0.)):
        optimum = expected(plan(rate,rho),rate,rho)
        for count in (1,4,16):
            trained, baseline = [], []
            for trial in range(48):
                rng = random.Random(f'calibration/{rate}/{rho}/{count}/{trial}')
                history = [sample_batch(193,rate,rho,rng) for _ in range(count)]
                p, r = estimate(history)
                trained.append(expected(plan(p,r),rate,rho))
                baseline.append(expected(plan(p,0),rate,rho))
            yield (rate,rho,count,48,mean(trained),mean(baseline),optimum,
                   sum(a>b for a,b in zip(trained,baseline)))


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('p','rho','historical_batches','independent_fits','estimated_calls',
                     'iid_estimated_p_calls','known_parameter_calls','fits_worse_than_iid'))
    writer.writerows(results())
