"""Preregistered synthetic recovery experiment; standard-library Python."""
import argparse
import csv
import math
import random
from collections import defaultdict
from itertools import accumulate
from pathlib import Path
from statistics import mean, stdev

from gauge import constrain, local

MODULUS = 100
GAPS = (10, 25, 40, 100)
MODES = ("intermittent", "uniform", "sustained")
METRICS = ("covers_truth", "correct_single", "wrong_single", "ambiguous",
           "inconsistent", "abstain", "shortfall")
METHODS = ("min_delta", "strict_gap", "local", "anchored")
GROUPS = 24
GROUP_SIZE = 4
N = GROUPS * GROUP_SIZE


def synthesize(mode, seed):
    rng = random.Random(seed)
    initial = rng.randrange(MODULUS)
    counts = []
    active = False
    for _ in range(N * max(GAPS)):
        if mode == "intermittent":
            if rng.random() < (0.12 if active else 0.04):
                active = not active
            count = rng.randint(1, 4) if active else 0
        elif mode == "uniform":
            count = rng.randint(0, 4)
        else:
            count = rng.randint(2, 4)
        counts.append(count)
    return list(accumulate(counts, initial=initial))


def record(counter, truth, prediction, abstained=False):
    if abstained:
        counter["abstain"] += 1
        return
    if prediction is None:
        counter["inconsistent"] += 1
        return
    low, high = prediction
    contains = low <= truth <= high and (truth - low) % MODULUS == 0
    counter["covers_truth"] += int(contains)
    if low < high:
        counter["ambiguous"] += 1
    else:
        counter["correct_single" if contains else "wrong_single"] += 1


def evaluate(track, gap, rate):
    upper = gap * rate
    results = {method: dict.fromkeys(METRICS, 0) for method in METHODS}
    for group in range(GROUPS):
        times = [(group * GROUP_SIZE + i) * gap for i in range(GROUP_SIZE + 1)]
        registers = [track[t] % MODULUS for t in times]
        truth = [track[b] - track[a] for a, b in zip(times, times[1:])]
        pairs = list(zip(registers, registers[1:]))
        local_options = [local(a, b, MODULUS, upper) for a, b in pairs]
        anchored = constrain(local_options, MODULUS, sum(truth))
        for i, (a, b) in enumerate(pairs):
            residue = (b - a) % MODULUS
            record(results["min_delta"], truth[i], (residue, residue))
            results["min_delta"]["shortfall"] += truth[i] - residue
            record(results["strict_gap"], truth[i], local_options[i],
                   abstained=upper >= MODULUS)
            record(results["local"], truth[i], local_options[i])
            record(results["anchored"], truth[i], anchored[i])
    return results


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    summaries = defaultdict(list)
    for mode in MODES:
        for seed in range(64):
            track = synthesize(mode, seed)
            for gap in GAPS:
                for rate in (4, 2):
                    for method, counts in evaluate(track, gap, rate).items():
                        rows.append(dict(mode=mode, seed=seed, gap=gap, rate=rate,
                                         method=method, n=N, **counts))
                        summaries[mode, gap, rate, method].append(counts)
    write_csv(out / "seed_counts.csv", list(rows[0]), rows)
    stats = []
    for (mode, gap, rate, method), units in summaries.items():
        for metric in METRICS:
            if metric == "shortfall" and method != "min_delta":
                continue
            values = [unit[metric] / N for unit in units]
            center = mean(values)
            half_width = 1.96 * stdev(values) / math.sqrt(len(values))
            low = max(0, center - half_width)
            high = center + half_width
            if metric != "shortfall":
                high = min(1, high)
            stats.append(dict(mode=mode, gap=gap, rate=rate, method=method,
                              metric=metric, seeds=len(units), n=len(units)*N,
                              mean=f"{center:.6f}", low95=f"{low:.6f}",
                              high95=f"{high:.6f}"))
    write_csv(out / "summary.csv", list(stats[0]), stats)
    print(f"{len(rows)} seed-method rows, {len(stats)} summary rows; {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    run(parser.parse_args().out)
