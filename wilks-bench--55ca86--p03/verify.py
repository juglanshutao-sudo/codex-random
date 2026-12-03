"""Check the Monte Carlo results independently of the sample generator."""
import argparse
import csv
import json
import math
import tempfile
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

import numpy as np

from wilks import audit, plan


def cdf(x, margin):
    if margin == "uniform":
        return min(1., max(0., x))
    if margin == "lognormal":
        return NormalDist().cdf(math.log(x) / .8) if x > 0 else 0.
    def triangle(z):
        if z <= 0:
            return 0.
        if z >= 1:
            return 1.
        return 2*z*z if z <= .5 else 1 - 2*(1-z)**2
    return .8*triangle(x) + .2*triangle(x-2)


def binomial_tail(n, r, t):
    """Independent direct finite sum; r is a 1-based rank."""
    return min(1., math.fsum(math.comb(n, j)*t**j*(1-t)**(n-j) for j in range(r)))


def analytic(row):
    b, m, rho = int(row["batches"]), int(row["repeats"]), float(row["rho"])
    name, margin, h = row["method"], row["margin"], float(row["grid"])
    q = {"uniform": .95, "lognormal": math.exp(.8*NormalDist().inv_cdf(.95)),
         "bimodal": 3 - math.sqrt(.125)}[margin]
    threshold = q
    if name.endswith("_floor"):
        threshold = math.ceil(q/h)*h
    elif name.endswith(("_upper","_reported")):
        threshold = (math.ceil(q/h)-1)*h
    t = cdf(threshold, margin)
    if not name.startswith("pooled"):
        return binomial_tail(b, int(row["batch_rank"] or b), t)
    r = int(row["pooled_rank"])
    if rho == 0 or m == 1:
        return binomial_tail(b*m, r, t)
    if rho == 1:
        return binomial_tail(b, math.ceil(r/m), t)
    # G(z) = (1-rho)*(1-t+t*z)^m + rho*(1-t+t*z^m).
    # B independent batches contribute G(z)^B. All terms are nonnegative.
    block = np.array([(1-rho)*math.comb(m, k)*t**k*(1-t)**(m-k) for k in range(m+1)])
    block[0] += rho*(1-t)
    block[m] += rho*t
    distribution = np.ones(1)
    for _ in range(b):
        distribution = np.convolve(distribution, block)
    if not math.isclose(math.fsum(distribution), 1., abs_tol=1e-12):
        raise ArithmeticError("batch-count polynomial lost probability mass")
    return min(1., math.fsum(distribution[:r]))


def check_ranks():
    cases = 0
    for p in [Fraction(1,2), Fraction(3,4), Fraction(19,20)]:
        for g in [Fraction(3,4), Fraction(9,10), Fraction(19,20)]:
            for n in [0, 1, 2, 4, 12, 35, 58, 59, 60, 94, 150]:
                expected = None
                tail = 0
                for k in range(n):
                    tail += math.comb(n,k)*p**k*(1-p)**(n-k)
                    if tail >= g:
                        expected = k+1
                        break
                assert plan(n, float(p), float(g))["rank"] == expected, (n,p,g,expected)
                cases += 1
    return cases


def check_inputs():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"input.csv"
        head = "batch,position,reading\n"
        path.write_text(head + "b1,A,-0.3\nb2,A,-0.2\nb1,B,9.1\n")
        kw = (path, "A", .5, .75)
        assert audit(*kw, "latent", "floor", ".1")["upper_limit"] == "-0.1"
        assert audit(*kw, "reported", "floor", ".1")["upper_limit"] == "-0.2"
        assert audit(*kw, "latent", "nearest", ".1")["upper_limit"] == "-0.15"
        assert audit(*kw, "latent", "ceil", ".1")["upper_limit"] == "-0.2"
        assert audit(path, "A", .95, .95, "latent", "none", "0")["upper_limit"] is None
        for rows in ["", "b,A,nan\n", "b,A,.1\nb,A,.1\n", "b,A,.14\n", "b,B,.5\n"]:
            path.write_text(head+rows)
            try:
                audit(*kw, "latent", "floor", ".1")
            except ValueError:
                continue
            raise AssertionError(f"invalid input accepted: {rows!r}")


def verify(out):
    with (out/"rates.csv").open() as f:
        rates = list(csv.DictReader(f))
    discrepancies = []
    for row in rates:
        truth = analytic(row)
        n, estimate = int(row["trials"]), float(row["rate"])
        se = math.sqrt(truth*(1-truth)/n)
        err = abs(estimate-truth)
        assert err <= 5*se + 1e-12, (row, truth, err)
        discrepancies.append(dict(cell=row["cell"], margin=row["margin"], method=row["method"],
                                  analytic=truth, observed=estimate, se=se, abs_error=err))
    check_inputs()
    return dict(rank_cases=check_ranks(), input_checks=10, rates=len(rates),
                analytic_checks=len(discrepancies),
                max_mc_standard_errors=max(d["abs_error"]/d["se"] for d in discrepancies if d["se"]>1e-10),
                checked=discrepancies)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.directory), indent=2))
