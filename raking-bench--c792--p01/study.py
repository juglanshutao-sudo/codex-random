"""Fixed paired design. The fit function receives seed weights and margins only."""

import csv
import gzip
import json
import random
from math import exp, fsum
from pathlib import Path
from statistics import median

from raking import compare, margins, total_variation

SEEDS = range(41000, 41064)
SPARSE_ZEROS = {(0,0), (0,3), (1,2), (2,1), (3,4)}
METRICS = ["one_error", "ipf_error", "one_tv", "ipf_tv", "tv_gain", "sweeps"]


def normalize(table):
    total = fsum(map(fsum, table))
    return [[x / total for x in row] for row in table]


def case(seed, support, bias):
    rng = random.Random(seed)
    truth = [[rng.uniform(1, 10) for _ in range(5)] for _ in range(4)]
    row_factors = [exp(rng.uniform(-1.4, 1.4)) for _ in range(4)]
    col_factors = [exp(rng.uniform(-1.4, 1.4)) for _ in range(5)]
    interactions = [[exp(rng.uniform(-1.2, 1.2)) for _ in range(5)] for _ in range(4)]
    if support == "sparse":
        for i, j in SPARSE_ZEROS:
            truth[i][j] = 0
    truth = normalize(truth)
    initial = [[x * row_factors[i] * col_factors[j] *
                (interactions[i][j] if bias == "interaction" else 1)
                for j, x in enumerate(row)] for i, row in enumerate(truth)]
    return truth, normalize(initial)


def trial(seed, support, bias):
    truth, initial = case(seed, support, bias)
    rows, columns = margins(truth)
    fit = compare(initial, rows, columns)
    one, ipf = fit["one_sweep"], fit["ipf"]
    one_tv, ipf_tv = total_variation(one["table"], truth), total_variation(ipf["table"], truth)
    return {"seed": seed, "support": support, "bias": bias, "truth": truth, "initial": initial,
            "rows": rows, "columns": columns, "one_table": one["table"], "ipf_table": ipf["table"],
            "one_error": one["error"], "ipf_error": ipf["error"], "sweeps": ipf["sweeps"],
            "one_tv": one_tv, "ipf_tv": ipf_tv, "tv_gain": one_tv-ipf_tv,
            "status": ipf["status"], "max_sweeps": 500, "tolerance": 1e-10}


def witness():
    a, b = [[45,5],[5,45]], [[5,45],[45,5]]
    rows, columns = margins(a)
    initial = [[1,1],[1,1]]
    estimate = compare(initial, rows, columns)["ipf"]["table"]
    return {"truth_a": a, "truth_b": b, "margins_a": margins(a), "margins_b": margins(b),
            "initial": initial, "common_fit": estimate, "truths_tv": total_variation(a,b),
            "fit_tv_a": total_variation(estimate,a), "fit_tv_b": total_variation(estimate,b)}


def summary(records):
    groups = {}
    for support in ("dense", "sparse"):
        for bias in ("separable", "interaction"):
            group = [row for row in records if row["support"] == support and row["bias"] == bias]
            stats = {metric: {"min": min(row[metric] for row in group),
                              "median": median(row[metric] for row in group),
                              "max": max(row[metric] for row in group)} for metric in METRICS}
            stats["n"] = len(group)
            stats["ipf_tv_worse"] = sum(row["tv_gain"] < 0 for row in group)
            groups[support+"_"+bias] = stats
    converged = sum(row["ipf_error"] <= 1e-10 and row["status"] == "converged" for row in records)
    hundredfold = sum(row["one_error"] > 0 and row["ipf_error"] <= row["one_error"]/100 for row in records)
    w = witness()
    checks = {
        "H1": converged == 256 and hundredfold / 256 >= .95,
        "H2": max(row["ipf_tv"] for row in records if row["bias"] == "separable") <= 1e-8,
        "H3": converged == 256 and all(groups[g+"_interaction"]["ipf_tv"]["median"] >= .04
                                       for g in ("sparse","dense")),
        "H4": w["margins_a"] == w["margins_b"] and w["truths_tv"] >= .5
              and max(w["fit_tv_a"], w["fit_tv_b"]) >= .25}
    return {"protocol": 1, "pairs": len(records), "converged": converged,
            "hundredfold": hundredfold, "criteria": checks, "groups": groups, "witness": w}


def experiment(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    records = [trial(seed,support,bias) for seed in SEEDS
               for support in ("dense","sparse") for bias in ("separable","interaction")]
    payload = "".join(json.dumps(r, separators=(",",":"), allow_nan=False)+"\n" for r in records)
    (folder/"pairs.jsonl.gz").write_bytes(gzip.compress(payload.encode(), mtime=0))
    fields = ["seed", "support", "bias", "status", *METRICS]
    with (folder/"metrics.csv").open("w", newline="", encoding="utf8") as output:
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    result = summary(records)
    (folder/"summary.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    return result
