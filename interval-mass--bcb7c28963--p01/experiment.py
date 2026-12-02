"""Recreate the paired inspection-schedule experiment in docs/protocol.md."""
import argparse
from bisect import bisect_left, bisect_right
import csv
import gzip
import io
import json
import math
from pathlib import Path
import random
import statistics

from interval_mass import fit, cdf, sorted_midpoints

SEED = 73001
REPEATS = 40
SUBJECTS = 96
GRID = [(j + .5) * 12 / 240 for j in range(240)]
LAWS = ("increasing", "decreasing")
SCHEDULES = ("synchronous", "independent", "informative")


def lifetime(u, law):
    return 12 * (math.sqrt(u) if law == "increasing" else 1 - math.sqrt(1 - u))


def true_cdf(t, law):
    return (t/12)**2 if law == "increasing" else 1 - (1 - t/12)**2


def observe(t, phase):
    visits = [0] + [v for k in range(4) if 0 < (v := phase + 3*k) < 12] + [12]
    i = bisect_left(visits, t)
    return visits[i - 1], visits[i]


def simulate(repeat, law):
    rng = random.Random(SEED + repeat)
    records = []
    for i in range(SUBJECTS):
        t = lifetime(rng.random(), law)
        independent = .75 * rng.randrange(4)
        informative = .75 * (math.floor(t/.75) % 4)
        records.append((i, t, (0, independent, informative)))
    return records


def measure(rows, law, regional=False):
    m = fit(rows)
    midpoints = sorted_midpoints(rows)
    e_mid, e_tb, widths = [], [], []
    for t in GRID:
        truth = true_cdf(t, law)
        lo, rep, hi = cdf(m, t)
        e_mid.append(abs(bisect_right(midpoints, t)/len(rows) - truth))
        e_tb.append(abs(rep - truth))
        widths.append(hi - lo)
    em, et = statistics.fmean(e_mid), statistics.fmean(e_tb)
    result = {"midpoint_iae": em, "turnbull_iae": et, "difference": et - em,
            "width": statistics.fmean(widths), "cells": len(m["cells"]),
            "iterations": m["iterations"], "gap": m["gap"], "converged": m["converged"]}

    if regional:
        diff = [a - b for a, b in zip(e_tb, e_mid)]
        for name, section in (("early", diff[:60]), ("interior", diff[60:180]),
                              ("late", diff[180:])):
            result[name] = statistics.fmean(section)
    return result


def summarize(metrics):
    result = []
    for law in LAWS:
        for schedule in SCHEDULES:
            group = [row for row in metrics if row["law"] == law and row["schedule"] == schedule]
            diff = [row["difference"] for row in group]
            record = {"law": law, "schedule": schedule, "replicates": len(group)}
            for field in ("midpoint_iae", "turnbull_iae", "difference", "width"):
                record[field] = statistics.fmean(row[field] for row in group)
            record.update(mcse=statistics.stdev(diff) / math.sqrt(len(group)),
                          midpoint_wins=sum(d > 0 for d in diff),
                          turnbull_wins=sum(d < 0 for d in diff),
                          unconverged=sum(not row["converged"] for row in group),
                          max_gap=max(row["gap"] for row in group))
            result.append(record)
    return result


def run(dest):
    dest.mkdir(parents=True, exist_ok=True)
    metrics = []
    with (dest/"raw.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(["replicate", "law", "schedule", "subject", "T", "offset", "L", "R"])
                for r in range(REPEATS):
                    for law in LAWS:
                        sample = simulate(r, law)
                        for index, schedule in enumerate(SCHEDULES):
                            rows = []
                            for i, t, phases in sample:
                                phase = phases[index]
                                l, right = observe(t, phase)
                                writer.writerow([r, law, schedule, i, t, phase, l, right])
                                rows.append((l, right))
                            metrics.append({"replicate": r, "law": law, "schedule": schedule,
                                            **measure(rows, law)})
    with (dest/"replicates.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=metrics[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(metrics)
    (dest/"summary.json").write_text(json.dumps(summarize(metrics), indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
