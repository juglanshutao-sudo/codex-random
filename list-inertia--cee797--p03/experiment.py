#!/usr/bin/env python3
"""Run exact finite-horizon and paired sampled experiments from the command line."""
import argparse
import csv
import json
import math
import random
import statistics
import tempfile
from contextlib import ExitStack
from fractions import Fraction as F
from pathlib import Path

from certificate import write_certificate
from model import finite, mean_gap, normalized, simulate


def cli():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--weights", default="6,3,1", help="nonnegative integer, decimal or rational weights")
    p.add_argument("--rho", default="0,1/4,1/2,3/4,9/10,1", help="comma-separated persistence grid")
    p.add_argument("--initial", help="initial permutation of zero-based item IDs (default is 0,1,...)")
    p.add_argument("--steps", type=int, default=60)
    p.add_argument("--replicates", type=int, default=512, help="number of independent paired request traces per rho")
    p.add_argument("--seed", type=int, default=8306)
    p.add_argument("--mode", choices=["both", "sample"], default="both", help="sample skips factorial state propagation")
    p.add_argument("--limit", action="store_true", help="solve stationary costs and cold-start contributions, n <= 4")
    p.add_argument("--certify", action="store_true", help="derive the exact finite-horizon Bernstein coefficients and root-count certificate")
    p.add_argument("--bisect", type=int, default=8, help="refinements of strict sign changes on the given grid")
    p.add_argument("--out", required=True, type=Path, help="new output directory")
    a = p.parse_args()
    try:
        weights = normalized(a.weights.split(","))
        initial = tuple(range(len(weights))) if a.initial is None else tuple(map(int, a.initial.split(",")))
        grid = sorted({F(s) for s in a.rho.split(",")})
        if sorted(initial) != list(range(len(weights))):
            raise ValueError("initial must contain every item exactly once")
        if not grid or grid[0] < 0 or grid[-1] > 1:
            raise ValueError("rho must lie in [0,1]")
        if a.steps < 1 or a.replicates < 2 or a.bisect < 0:
            raise ValueError("steps >= 1, replicates >= 2 and bisect >= 0 required")
        if len(weights) > 6 and a.mode == "both":
            raise ValueError("exact computation supports n <= 6; use --mode sample")
        if a.certify and a.mode != "both":
            raise ValueError("--certify requires exact mode")
        if a.limit and (a.mode == "sample" or len(weights) > 4):
            raise ValueError("--limit requires exact mode and n <= 4")
        if a.out.exists():
            raise ValueError(f"output path exists: {a.out}; select a fresh path")
    except (ValueError, ZeroDivisionError) as error:
        p.error(str(error))
    return a, weights, initial, grid


def paired_intervals(differences, weights, steps):
    """Pointwise uncertainty across independent traces using a fixed support bound."""
    gap = statistics.mean(differences)
    size = len(differences)
    se = statistics.stdev(differences) / math.sqrt(size)
    # A single step, two items or one possible request determines the paired gap.
    if steps == 1 or len(weights) <= 2 or sum(w > 0 for w in weights) == 1:
        return gap, se, gap, gap, "proved_constant", gap, gap
    # First cost is shared. Each later difference lies in [1-n, n-1].
    bound = (len(weights)-1) * (steps-1) / steps
    margin = 2 * bound * math.sqrt(math.log(40) / (2*size))
    low, high = max(-bound, gap-margin), min(bound, gap+margin)
    if se == 0:
        return gap, se, "", "", "no_sample_variation", low, high
    return gap, se, gap-1.96*se, gap+1.96*se, "normal_approx", low, high


def experiment(a, weights, initial, grid, out):
    config = {"weights": weights, "initial": initial, "rho": list(map(str,grid)), "steps": a.steps,
              "replicates": a.replicates, "seed": a.seed, "bisect": a.bisect, "mode": a.mode, "limit": a.limit, "certify": a.certify}
    (out/"config.json").write_text(json.dumps(config, indent=2) + "\n")
    source = random.Random(a.seed)
    fixed = sum(F(i*w, sum(weights)) for i,w in enumerate(sorted(weights, reverse=True),1))
    gaps = {}
    with ExitStack() as stack:
        def writer(name, fields):
            csvout = csv.writer(stack.enter_context((out / name).open("w", newline="")))
            csvout.writerow(fields.split())
            return csvout.writerow
        report = writer("summary.csv", "rho exact_mtf exact_transpose exact_gap static_frequency_sorted stationary_mtf stationary_transpose cold_gap_per_step sample_mtf sample_transpose sample_static sample_gap paired_se approx_ci95_low approx_ci95_high ci_status bounded_ci95_low bounded_ci95_high")
        step_row = writer("steps.csv", "rho step mtf transpose gap cumulative_gap") if a.mode == "both" else None
        replicate = writer("replicates.csv", "rho replicate seed mtf_total transpose_total static_total adjacent_repeats " +
                           " ".join(f"count_{i}" for i in range(len(weights))))
        trace = writer("trace.csv", "rho replicate step request mtf_cost transpose_cost static_cost")
        for rho in grid:
            fields = ["", "", "", float(fixed), "", "", ""]
            if a.mode == "both":
                curves, limits = finite(weights, rho, initial, a.steps, a.limit)
                m, t = (sum(curves[r])/a.steps for r in ("mtf","transpose"))
                gaps[rho] = m-t
                fields[:3] = map(float, (m, t, m-t))
                total = F(0)
                for i, (mc, tc) in enumerate(zip(curves["mtf"], curves["transpose"]),1):
                    total += mc-tc
                    step_row([rho, i, float(mc), float(tc), float(mc-tc), float(total/i)])
                if a.limit:
                    sm, st = limits["mtf"], limits["transpose"]
                    fields[4:] = map(float,(sm, st, m-t-(sm-st)))
            diffs, totals = [], [0, 0, 0]
            for j in range(a.replicates):
                seed = source.getrandbits(64)
                costs, counts, repeats, events = simulate(weights, rho, initial, a.steps, random.Random(seed))
                replicate([rho, j, seed, *costs, repeats, *counts])
                if j == 0:
                    for i, event in enumerate(events,1):
                        trace([rho, j, i, *event])
                diffs.append((costs[0]-costs[1])/a.steps)
                totals = [x+y for x,y in zip(totals,costs)]
            intervals = paired_intervals(diffs, weights, a.steps)
            report([rho, *fields, *(v/(a.steps*a.replicates) for v in totals), *intervals])
    if a.certify:
        write_certificate(weights, initial, a.steps, a.bisect, out)
    if a.mode == "both":
        crossings = []
        for lo, hi in zip(grid, grid[1:]):
            left, right = gaps[lo], gaps[hi]
            if left * right >= 0:
                continue
            original = [str(lo), str(hi)]
            for _ in range(a.bisect):
                mid = (lo+hi)/2
                value = mean_gap(weights, mid, initial, a.steps)
                if not value:
                    lo = hi = mid
                    left = right = F(0)
                    break
                if left*value < 0:
                    hi, right = mid, value
                else:
                    lo, left = mid, value
            crossings.append({"source_interval": original, "lo":str(lo),"hi":str(hi),
                              "lo_gap":float(left),"hi_gap":float(right),
                              "lo_sign":(left>0)-(left<0),"hi_sign":(right>0)-(right<0)})
        (out/"crossings.json").write_text(json.dumps({"strict_sign_changes":crossings,
                 "grid_ties":[str(r) for r in grid if not gaps[r]]},indent=2)+"\n")


def main():
    a, weights, initial, grid = cli()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as staging:
        folder = Path(staging) / "result"
        folder.mkdir()
        experiment(a, weights, initial, grid, folder)
        folder.rename(a.out)
    print((a.out/"summary.csv").read_text(), end="")
    if a.mode == "both":
        print((a.out/"crossings.json").read_text(), end="")
    if a.certify:
        print((a.out/"certificate.json").read_text(), end="")


if __name__ == "__main__":
    main()
