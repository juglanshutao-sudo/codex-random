"""Frozen Monte Carlo design and summaries. All estimation inputs are 2D radii."""
import csv
from itertools import product
import json
import math
from statistics import fmean, stdev
from spheres import draw, geometry, summarize

METHODS = ("naive", "geometry", "size", "dual", "geometry_raw", "dual_raw")


def groups():
    grid = product((1.15, 1.5, 2.0, 3.0), (.25, .5), (200, 800))
    for group, (ratio, p, n) in enumerate(grid):
        yield group, ratio, p, n


def observed_q(a, b, p, floor):
    def survive(r):
        return math.sqrt(((r-floor)/r)*(1+floor/r))
    u, _, t = geometry(a, b)
    return p*t / ((1-p)*u*survive(a) + p*survive(b))


def ratio_se(x, y):
    """Delta method for ratio of two RMSEs from paired squared errors."""
    mx, my = fmean(x), fmean(y)
    ratio = math.sqrt(mx/my)
    influence = [0.5*ratio*(xx/mx - yy/my) for xx, yy in zip(x, y)]
    return ratio, stdev(influence)/math.sqrt(len(x))


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def group_stats(rows, p):
    stats = []
    for method in METHODS:
        errors = [r[method]-p for r in rows]
        squared = [x*x for x in errors]
        rmse = math.sqrt(fmean(squared))
        raw = {"geometry":"geometry_raw", "dual":"dual_raw"}.get(method, method)
        stats.append(dict(method=method, repeats=len(rows), bias=fmean(errors), rmse=rmse,
                          bias_mcse=stdev(errors)/math.sqrt(len(rows)),
                          rmse_mcse=stdev(squared)/(2*rmse*math.sqrt(len(rows))) if rmse else 0,
                          raw_outside_rate=fmean(not 0 <= r[raw] <= 1 for r in rows)))
    return stats


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    raw, summary, tests, controls = [], [], [], []
    for g, ratio, p, n in groups():
        for path, offset in [("centers", 0), ("conditional", 1_000_000)]:
            context = dict(group=g, path=path, ratio=ratio, fraction=p)
            reps = []
            for j in range(200):
                seed = 100000 + g*1000 + j + offset
                profiles, attempts = draw(1, ratio, p, n, seed, path)
                reps.append(dict(**context, rep=j, seed=seed, **summarize(profiles, attempts, 1, ratio)))
            raw.extend(reps)
            summary.extend(dict(**context, n=n, **row) for row in group_stats(reps, p))
            q = observed_q(1, ratio, p, 0)
            observed = sum(row["tail_count"] for row in reps)/(n*len(reps))
            controls.append(dict(**context, n=n, repetitions=len(reps), expected=q, observed=observed,
                                 z=(observed-q)/math.sqrt(q*(1-q)/(n*len(reps)))))
            if path == "centers" and n == 800 and ratio >= 2:
                naive = [(r["naive"]-p)**2 for r in reps]
                dual = [(r["dual"]-p)**2 for r in reps]
                value, se = ratio_se(dual, naive)
                tests.append(dict(**context, n=n, repeats=len(reps), rmse_ratio=value, paired_mcse=se,
                                  ci95_lo=max(0, value-1.959964*se), ci95_hi=value+1.959964*se,
                                  meets=value <= .7))
    stress = []
    for case, b, p, floor in [("all_small", 2, 0, 0), ("all_large", 2, 1, 0),
                               ("near_tie", 1.000001, .5, 0), ("lost_caps", 2, .25, .75)]:
        for j in range(200):
            seed = 8000000 + j
            profiles, attempts = draw(1, b, p, 200, seed, "centers", floor)
            stress.append(dict(case=case, ratio=b, fraction=p, floor=floor, seed=seed,
                               expected_observed_q=observed_q(1, b, p, floor),
                               **summarize(profiles, attempts, 1, b)))
    for name, data in [("repetitions", raw), ("metrics", summary), ("primary", tests),
                       ("generator_checks", controls), ("stress", stress)]:
        table(out / f"{name}.csv", data)
    result = dict(groups=16, repeats_per_group=200, paths=2, rows=len(raw), stress_rows=len(stress),
                  registered_threshold=.7, supported_in_all_four=all(x["meets"] for x in tests),
                  max_abs_generator_z=max(abs(x["z"]) for x in controls))
    (out / "verdict.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    return result
