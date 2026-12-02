"""Rebuild the preregistered paired experiment (standard library, no network)."""
import argparse
import csv
import hashlib
import json
import random
import statistics as stats
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from toll import Job, order, pair_ledger, weighted_completion

FAMILIES = ("compact", "mixture", "correlated", "constant-ratio")
POLICIES = ("input", "truth", "scale", "jitter", "reverse")


def tape(family, seed):
    r = random.Random(f"{family}/{seed}/tape")
    jobs = []
    for i in range(80):
        if family == "constant-ratio":
            w = r.randint(1, 15)
            p = 2*w
        elif family == "compact":
            p, w = r.randint(1, 12), r.randint(1, 7)
        else:
            p = r.randint(1, 4) if r.random() < .8 else r.randint(20, 45)
            w = max(1, p+r.randint(-2, 2)) if family == "correlated" else r.randint(1, 7)
        jobs.append(Job(str(i), p, p, w))
    return jobs


def predictions(jobs, policy, rng):
    maximum = max(j.actual for j in jobs)
    def est(p):
        if policy == "scale":
            return 3*p
        if policy == "jitter":
            return max(1, p+rng.randint(-2, 2))
        if policy == "reverse":
            return maximum+1-p
        return p
    return [replace(j, estimate=est(j.actual)) for j in jobs]


def interval(diffs):
    rng = random.Random(32719)
    draws = sorted(stats.fmean(rng.choices(diffs, k=len(diffs))) for _ in range(2000))
    return [stats.fmean(diffs), draws[49], draws[1949]]


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(out):
    rows, swaps, summary = [], [], {}
    for family in FAMILIES:
        paired_mae, paired_regret = [], []
        for seed in range(40):
            jobs = tape(family, seed)
            ideal = order(jobs, "oracle")
            baseline = weighted_completion(ideal)
            swap_costs = []
            for i, (a,b) in enumerate(zip(ideal, ideal[1:])):
                charge = b.actual*a.weight-a.actual*b.weight
                if charge > 0:
                    swap_costs.append((charge, i))
            swap = dict(family=family, seed=seed)
            for key, choose in [("min", min), ("max", max)]:
                charge, idx = choose(swap_costs) if swap_costs else (None, None)
                if charge is not None:
                    perm = ideal.copy()
                    perm[idx], perm[idx+1] = perm[idx+1], perm[idx]
                    if weighted_completion(perm)-baseline != charge or pair_ledger(perm,0)[1] != 1:
                        raise ArithmeticError("adjacent swap verification failed")
                swap.update({key+"_index":idx,key+"_charge":charge})
            swaps.append(swap)
            lookup = {}
            for policy in POLICIES:
                est = predictions(jobs, policy, random.Random(f"{family}/{seed}/jitter"))
                sequence = order(est, "input" if policy == "input" else "predicted")
                regret, flips, _ = pair_ledger(sequence, 0)
                cost = weighted_completion(sequence)
                if cost - baseline != regret:
                    raise ArithmeticError(f"unreconciled {family} {seed} {policy}")
                mae = stats.fmean(abs(j.estimate-j.actual) for j in est)
                lookup[policy]=(mae,regret)
                rows.append(dict(family=family, seed=seed, policy=policy, n=len(jobs),
                                 mae="" if policy=="input" else mae, total=cost, oracle=baseline,
                                 regret=regret, relative_regret=float(Fraction(regret,baseline)), flips=flips))
            a,b = lookup["scale"],lookup["jitter"]
            paired_mae.append(a[0]-b[0])
            paired_regret.append(a[1]-b[1])
        errs, loss = interval(paired_mae), interval(paired_regret)
        summary[family] = {"scale_minus_jitter_mae_mean_ci95": errs,
                           "scale_minus_jitter_regret_mean_ci95": loss,
                           "H2_supported": errs[1]>0 and loss[2]<0}
    out.mkdir(parents=True, exist_ok=True)
    write_table(out/"raw.csv", rows)
    write_table(out/"single-swaps.csv", swaps)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    for filename in ("raw.csv","single-swaps.csv","summary.json"):
        print(hashlib.sha256((out/filename).read_bytes()).hexdigest(), filename)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    run(parser.parse_args().out)
