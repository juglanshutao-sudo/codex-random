"""Run the frozen, paired reflow study. Python standard library only."""
import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from breakwater import first_fit, measure, optimize

PROFILES = {
    "short": (1, 2, 2, 3, 3, 4, 5, 6),
    "mixed": (2, 3, 4, 4, 5, 6, 7, 8, 9, 10),
    "tail": (1, 2, 3, 3, 4, 5, 6, 8, 12, 16, 20),
}
COLUMNS = "profile seed width position delta before_length after_length method raggedness churn upstream furthest".split()


def rows():
    for profile, population in PROFILES.items():
        for seed in range(40):
            rng = random.Random(seed)
            lengths = rng.choices(population, k=90)
            for width in (32, 48, 64):
                old = optimize(lengths, width)
                for position in (len(lengths)//8, len(lengths)//2, 7*len(lengths)//8):
                    for delta in (-4, 4):
                        new = lengths.copy()
                        new[position] = max(1, new[position] + delta)
                        methods = [("greedy", first_fit(new, width))]
                        methods.append(("quality-first", optimize(new, width, old, quality_first=True)))
                        for penalty in (0, 4, 16, 64):
                            methods.append((str(penalty), optimize(new, width, old, penalty)))
                        for method, ends in methods:
                            quality, churn = measure(new, width, ends, old)
                            changes = set(ends) ^ set(old)
                            yield (profile, seed, width, position, delta, lengths[position],
                                   new[position], method, quality, churn,
                                   sum(x <= position for x in changes),
                                   max((abs(x-position) for x in changes), default=0))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    aggregates = defaultdict(lambda: [0, 0, 0])
    with (out / "trials.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        for row in rows():
            writer.writerow(row)
            for group in ("all", f"{row[0]}/{row[2]}"):
                bucket = aggregates[group, row[7]]
                bucket[0] += 1
                bucket[1] += row[8]
                bucket[2] += row[9]
    report = {}
    for group, method in sorted(aggregates):
        count, cost, churn = aggregates[group, method]
        report.setdefault(group, {})[method] = dict(trials=count, raggedness=cost, churn=churn)
    free, stable = report["all"]["0"], report["all"]["16"]
    churn_gain = 1 - stable["churn"] / free["churn"]
    quality_loss = stable["raggedness"] / free["raggedness"] - 1
    report["hypothesis"] = dict(churn_reduction=churn_gain, raggedness_increase=quality_loss,
                                supported=churn_gain >= .25 and quality_loss <= .1)
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["hypothesis"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
