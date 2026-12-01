"""Diagnose rare extremes and certify exact MSE crossover intervals."""
import argparse
import csv
import gzip
from collections import Counter
from fractions import Fraction
from math import comb
from pathlib import Path

from experiment import CELLS, SIZES, csv_table
from furnace import hd_weights, median_weights, risk


def majority_probability(n, p):
    # A strict majority can be positive or negative, two disjoint events.
    q = p/2
    return 2*sum(comb(n,j)*q**j*(1-q)**(n-j) for j in range(n//2+1,n+1))


def rare_diagnostics(data):
    hits = Counter()
    with gzip.open(data/"trials.csv.gz", "rt") as stream:
        for row in csv.DictReader(stream):
            n, pct, amp = map(int, (row["n"], row["epsilon_percent"], row["A"]))
            if pct and abs(float(row["median"])) == amp:
                hits[n,pct,amp] += 1
    output = []
    with (data/"cells.csv").open() as stream:
        for row in csv.DictReader(stream):
            n, pct, amp = map(int, (row["n"], row["epsilon_percent"], row["A"]))
            if not pct:
                continue
            probability = majority_probability(n, Fraction(pct,100))
            expected = probability*int(row["trials"])
            sim_delta = float(row["delta_mse"])
            exact_delta = Fraction(row["exact_delta"])
            output.append(dict(n=n, epsilon_percent=pct, A=amp, probability=str(probability),
                               expected_majority_samples=float(expected),
                               observed_majority_samples=hits[n,pct,amp],
                               exact_median_mse_from_majority=float(probability*amp**2),
                               mc_exact_delta_sign_disagree=(sim_delta*exact_delta < 0)))
    return output


def crossover(n, p):
    """On A>=1, conditional means are affine in A and conditional variances constant."""
    hd = hd_weights(n)
    ordinary = median_weights(n)
    def difference(amp):
        return risk(hd,p,amp)-risk(ordinary,p,amp)
    d1, d2, d3 = (difference(i) for i in (1,2,3))
    a = (d3-2*d2+d1)/2
    b = d2-d1-3*a
    c = d1-a-b
    def polynomial(x):
        return (a*x+b)*x+c
    if not (a > 0 and 2*a+b > 0 and d1 < 0):
        raise ValueError("This cell does not have the required monotonically rising crossing.")
    lo, hi = Fraction(1), Fraction(2)
    while polynomial(hi) < 0:
        lo, hi = hi, 2*hi
    while hi-lo > Fraction(1,1000000):
        mid = (lo+hi)/2
        if polynomial(mid) < 0:
            lo = mid
        else:
            hi = mid
    assert polynomial(lo) < 0 <= polynomial(hi)
    return dict(n=n,epsilon_percent=int(100*p), a=str(a), b=str(b), c=str(c),
                low=str(lo), high=str(hi), approximate=float((hi+lo)/2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    data = parser.parse_args().data
    csv_table(data/"rare_majorities.csv",rare_diagnostics(data))
    csv_table(data/"crossovers.csv",[crossover(n,Fraction(p,100)) for n in SIZES
                                    for p in sorted({pct for pct, _ in CELLS if pct})])
