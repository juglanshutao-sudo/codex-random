"""Regenerate protocol datasets, lock training decisions, then open held-out seeds."""
import argparse
import csv
import json
import math
import random
import statistics
from pathlib import Path

from exact import solve
from generate import grid, project
from schedule import audit, schedule

FIXED = ("tail", "successors", "scarce")
THRESHOLDS = (1, 2, 3, 4)
FACTORS = ("tasks", "resources", "network", "demand")


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def length(p, rule, threshold=2, seed=None):
    return audit(p, schedule(p, rule, threshold, seed))


def metadata(cell, cid, seed, p):
    return dict(cell=cid, **dict(zip(FACTORS, cell)), seed=seed, bound=p.bound)


def train(out):
    scores = {rule: [] for rule in (*FIXED, *THRESHOLDS)}
    rows = []
    for cid, cell in enumerate(grid()):
        for rep in range(6):
            seed = 100000 + 100 * cid + rep
            p = project(cell, seed)
            row = metadata(cell, cid, seed, p)
            for key in scores:
                val = length(p, key) if key in FIXED else length(p, "switch", key)
                scores[key].append(val / p.bound)
                row[str(key)] = val
            rows.append(row)
    write_csv(out / "train.csv", rows)
    avg = {key: statistics.fmean(values) for key, values in scores.items()}
    fixed = min(FIXED, key=avg.get)
    threshold = min(THRESHOLDS, key=avg.get)
    dump(out / "lock.json", dict(fixed=fixed, threshold=threshold, train_ratio=avg))
    return fixed, threshold


def test(out, fixed, threshold):
    rows, replicates, strata, groups = [], [], [], []
    rules = (*FIXED, "switch", "random")
    for cid, cell in enumerate(grid()):
        gains = []
        for rep in range(12):
            seed = 200000 + 100 * cid + rep
            p = project(cell, seed)
            row = metadata(cell, cid, seed, p)
            for rule in rules:
                runs = []
                for draw in range(4):
                    draw_seed = 10 * seed + draw
                    if draw == 0 and rule != "random":
                        draw_seed = None
                    val = length(p, rule, threshold, draw_seed)
                    replicates.append(dict(cell=cid, seed=seed, rule=rule, draw=draw,
                                           tie_seed=draw_seed, makespan=val))
                    runs.append(val)
                row[rule] = runs[0]
                row[rule + "4"] = min(runs)
            gains.append(100 * (row[fixed] - row["switch"]) / row[fixed])
            row["gain_percent"] = gains[-1]
            rows.append(row)
        strata.append(gains)
        groups.append(dict(cell=cid, **dict(zip(FACTORS, cell)), n=len(gains),
                           mean_gain_percent=statistics.fmean(gains),
                           wins=sum(g > 0 for g in gains), ties=gains.count(0),
                           losses=sum(g < 0 for g in gains),
                           degradation_rate=sum(g < 0 for g in gains) / len(gains)))
    write_csv(out / "test.csv", rows)
    write_csv(out / "draws.csv", replicates)
    write_csv(out / "cells.csv", groups)
    rng = random.Random(61513)
    boot = sorted(statistics.fmean(v for group in strata for v in rng.choices(group, k=len(group)))
                  for _ in range(3000))
    ci = [boot[math.floor(.025 * 2999)], boot[math.ceil(.975 * 2999)]]
    mean = statistics.fmean(row["gain_percent"] for row in rows)
    return dict(test_projects=len(rows), audited_test_schedules=len(replicates),
                fixed=fixed, threshold=threshold, mean_gain_percent=mean, ci95=ci,
                supported=mean >= 3 and ci[0] > 0,
                wins=sum(row["gain_percent"] > 0 for row in rows),
                ties=sum(row["gain_percent"] == 0 for row in rows),
                losses=sum(row["gain_percent"] < 0 for row in rows),
                mean_percent_above_bound={
                    rule: statistics.fmean(100 * (row[rule] / row["bound"] - 1) for row in rows)
                    for rule in (*rules, *(r + "4" for r in rules))})


def tiny(out, threshold):
    rows = []
    witnesses = []
    for cid, cell in enumerate(grid((8,))):
        for rep in range(2):
            seed = 300000 + 100 * cid + rep
            p = project(cell, seed)
            ex = solve(p)
            starts = ex["start"]
            profile = {r: [sum(p.demand[i][k] for i, j in enumerate(p.ids)
                               if starts[j] <= t < starts[j] + p.dur[i])
                           for t in range(ex["upper"])] for k, r in enumerate(p.resources)}
            audit(p, dict(start=starts, makespan=ex["upper"], load=profile, lower_bound=p.bound))
            witnesses.append(dict(seed=seed, **ex))
            row = metadata(cell, cid, seed, p)
            row.update({k: v for k, v in ex.items() if k != "start"})
            for rule in (*FIXED, "switch", "random"):
                row[rule] = length(p, rule, threshold, seed if rule == "random" else None)
                if row[rule] < ex["lower"]:
                    raise AssertionError("heuristic beat exact lower bound")
            rows.append(row)
    write_csv(out / "exact.csv", rows)
    dump(out / "exact-witnesses.json", witnesses)
    return dict(exact_projects=len(rows), certified=sum(row["proven"] for row in rows),
                switch_optimal=sum(row["proven"] and row["switch"] == row["lower"] for row in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="results")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fixed, threshold = train(out)
    summary = test(out, fixed, threshold)
    summary.update(tiny(out, threshold))
    dump(out / "summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
