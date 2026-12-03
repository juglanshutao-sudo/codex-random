"""Reproduce the fixed-schedule, perfectly calibrated binomial experiment."""
import argparse
from fractions import Fraction as F
from math import comb
from pathlib import Path
from calibration import Stratum, simulate_null, write_csv


def reference(rows):
    # E|X-np| = 2*n*p*(1-p)*Pr[Bin(n-1,p)=floor(np)], including integer means.
    total = sum(r.n for r in rows)
    expected = F(0)
    for r in rows:
        n, p = r.n, r.p
        if p == 0 or p == 1:
            continue
        k = int(n*p)
        mass = comb(n-1,k)*p**k*(1-p)**(n-1-k)
        expected += 2*n*p*(1-p)*mass
    return expected/total


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    observations, stats = [], []
    ps = [F(i,5) for i in range(1,5)]
    for n in (10,40,160):
        rows = [Stratum(p,n,0) for p in ps]  # Observed counts play no part in null draws.
        seed = 6400+n
        draws = list(simulate_null(rows, [F(0), F(1,2), F(1)], 400, seed))
        observations.extend(dict(n_per_level=n, seed=seed, **d) for d in draws)
        stats.append(dict(n_per_level=n, reps=len(draws), seed=seed, true_ece=0,
                          **{key+"_mean":float(sum(d[key] for d in draws)/len(draws)) for key in ("fine","coarse","cancelled")},
                          analytic_fine_ece_mean=float(reference(rows))))
    write_csv(out/"raw.csv", observations)
    write_csv(out/"grid.csv", stats)
    print((out/"grid.csv").read_text(), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new output directory")
    run(parser.parse_args().out)
