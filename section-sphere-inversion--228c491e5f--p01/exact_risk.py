"""Independent finite-binomial benchmark for the fixed-count threshold statistic.

No simulation or project estimator imports. The input CSV supplies the paired
Monte Carlo ratios for comparison only. Coverage is enumerated via test inversion.
"""
import argparse
import csv
from itertools import accumulate
import math
from pathlib import Path


def binomial_weights(n, q):
    if q == 0:
        return [1.0] + [0.0]*n
    if q == 1:
        return [0.0]*n + [1.0]
    mode = int((n+1)*q)
    values = [0.0]*(n+1)
    values[mode] = 1.0
    for k in range(mode, 0, -1):
        values[k-1] = values[k] * (k/(n-k+1)) * ((1-q)/q)
    for k in range(mode, n):
        values[k+1] = values[k] * ((n-k)/(k+1)) * (q/(1-q))
    total = math.fsum(values)
    return [v/total for v in values]


def benchmark(ratio, p, n):
    t = math.sqrt((ratio-1)*(ratio+1))/ratio
    q = p*ratio*t/(1+(ratio-1)*p)
    weights = binomial_weights(n, q)
    lower_tail = list(accumulate(weights))
    upper_tail = list(accumulate(reversed(weights)))[::-1]
    model_upper_tail = list(accumulate(reversed(binomial_weights(n, t))))[::-1]
    # Wilson inverts the score test; CP uses both inclusive binomial tails.
    z = 1.959963984540054
    wilson_limit = z*math.sqrt(n*q*(1-q))
    model_wilson_upper = n*t+z*math.sqrt(n*t*(1-t))
    wilson_coverage = exact_coverage = wilson_empty = exact_empty = 0.0
    dual_errors, naive_errors = [], []
    for k, prob in enumerate(weights):
        w = min(1.0, k/(n*t))
        estimate = w/(ratio*(1-w)+w)
        dual_errors.append(prob*(estimate-p)**2)
        naive_errors.append(prob*(k/n-p)**2)
        if abs(k-n*q) <= wilson_limit:
            wilson_coverage += prob
        if lower_tail[k] >= .025 and upper_tail[k] >= .025:
            exact_coverage += prob
        if k > model_wilson_upper:
            wilson_empty += prob
        if model_upper_tail[k] < .025:
            exact_empty += prob
    dual = math.sqrt(math.fsum(dual_errors))
    naive = math.sqrt(math.fsum(naive_errors))
    return dict(ratio=ratio, fraction=p, n=n, q=q, prob_zero=weights[0],
                dual_rmse=dual, naive_rmse=naive, rmse_ratio=dual/naive if naive else None,
                wilson_coverage=wilson_coverage, exact_coverage=exact_coverage,
                wilson_empty_probability=wilson_empty, exact_empty_probability=exact_empty)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=Path, default=Path("evidence/study/repetitions.csv"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    paired = {}
    with args.repetitions.open(newline="") as f:
        for r in csv.DictReader(f):
            if r["path"] != "centers":
                continue
            p = float(r["fraction"])
            key = float(r["ratio"]), p, int(r["n"])
            raw = paired.setdefault(key, ([], []))
            for field, lst in zip(("dual", "naive"), raw):
                lst.append((float(r[field])-p)**2)
    cancellation = (math.sqrt(1.5**2-1)-1)/.5
    cases = [("registered", ratio, p, 800) for ratio in (2, 3) for p in (.25, .5)]
    cases.extend([("near_cancellation", 1.5, .25, 800),
                  ("exact_cancellation", 1.5, cancellation, 800),
                  ("near_tie", 1.000001, .5, 200)])
    cases.extend(("abundance", 2, p, 800) for p in (0, .0001, .001, .01, .1, .9, 1))
    with args.out.open("w", newline="") as f:
        writer = None
        for label, ratio, p, n in cases:
            data = benchmark(ratio, p, n)
            errors = paired.get((ratio, p, n))
            data["mc_repetitions"] = len(errors[0]) if errors else 0
            data["mc_rmse_ratio"] = math.sqrt(math.fsum(errors[0])/math.fsum(errors[1])) if errors else None
            row = dict(case=label, **data)
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=row.keys())
                writer.writeheader()
            writer.writerow(row)


if __name__ == "__main__":
    main()
