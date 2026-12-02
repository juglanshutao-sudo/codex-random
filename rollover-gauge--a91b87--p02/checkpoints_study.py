"""Paired recovery with zero, partial, periodic or complete exact prefix observations."""
import argparse
import json
from itertools import accumulate, product
from pathlib import Path
from random import Random

from experiment import MODES, MODULUS, synthesize, write_csv
from gauge import analyze

PLANS = {"none": (), "end_only": (8,), "partial": (2, 4, 6),
         "pairs": (2, 4, 6, 8), "every": tuple(range(1, 9))}


def prefix_spec(m, rate, minutes, marks, observations):
    spec = {"modulus": m, "max_ticks_per_minute": rate,
            "readings": [dict(minute=t, reading=v) for t, v in zip(minutes, marks)],
            "checkpoints": [{"minute": minutes[i], "total_since_start": v}
                            for i, v in observations.items() if i < len(marks) - 1]}
    if len(marks) - 1 in observations:
        spec["total_ticks"] = observations[len(marks) - 1]
    return spec


def verify_checkpoints():
    rng = Random(426)
    projections = conflicts = 0
    for case in range(1200):
        m, rate, n = rng.randint(2, 6), rng.randint(0, 3), rng.randint(3, 6)
        gaps = [rng.randint(1, 4) for _ in range(n)]
        minutes = list(accumulate(gaps, initial=0))
        latent = [rng.randint(0, rate * g) for g in gaps]
        totals = list(accumulate(latent, initial=0))
        start = rng.randrange(m)
        marks = [(start + x) % m for x in totals]
        observations = {i: totals[i] for i in range(1, n + 1) if rng.randrange(2)}
        if case % 3 == 0 and observations:
            key = rng.choice(list(observations))
            observations[key] += rng.randint(1, m + 1)
        options = [[x for x in range(rate * gap + 1) if (marks[i] + x) % m == marks[i+1]]
                   for i, gap in enumerate(gaps)]
        expected = [set() for _ in gaps]
        for path in product(*options):
            if all(sum(path[:i]) == total for i, total in observations.items()):
                for values, value in zip(expected, path):
                    values.add(value)
        conflicts += int(not expected[0])
        result = analyze(prefix_spec(m, rate, minutes, marks, observations))
        for i, row in enumerate(result["intervals"]):
            d = row["anchored"]
            got = set(range(d["first"], d["last"] + 1, m)) if d["count"] else set()
            if got != expected[i]:
                raise AssertionError((case, i, got, expected[i]))
            projections += 1
    return {"cases": 1200, "inconsistent": conflicts, "projections": projections,
            "mismatches": 0}


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    raw, summary = [], []
    for mode in MODES:
        totals = {plan: 0 for plan in PLANS}
        for seed in range(64):
            track = synthesize(mode, seed)
            correct = dict.fromkeys(PLANS, 0)
            for start in range(0, 9600, 800):
                minutes = list(range(start, start + 801, 100))
                values = [track[t] for t in minutes]
                marks = [x % MODULUS for x in values]
                truth = [b - a for a, b in zip(values, values[1:])]
                for name, indices in PLANS.items():
                    obs = {i: values[i] - values[0] for i in indices}
                    rows = analyze(prefix_spec(MODULUS, 4, minutes, marks, obs))["intervals"]
                    for row, target in zip(rows, truth):
                        result = row["anchored"]
                        if not (result["count"] and result["first"] <= target <= result["last"]
                                and (target - result["first"]) % MODULUS == 0):
                            raise AssertionError((mode, seed, start, name, result, target))
                        correct[name] += int(result["count"] == 1)
            for plan, count in correct.items():
                raw.append(dict(mode=mode, seed=seed, plan=plan, n=96, covers_truth=96,
                                correct_single=count))
                totals[plan] += count
        for plan, count in totals.items():
            summary.append(dict(mode=mode, plan=plan, n=6144, covers_truth=6144, correct_single=count,
                                unique_fraction=round(count / 6144, 6)))
    write_csv(out / "checkpoints-seeds.csv", list(raw[0]), raw)
    write_csv(out / "checkpoints-summary.csv", list(summary[0]), summary)
    check = verify_checkpoints()
    (out / "checkpoints-oracle.json").write_text(json.dumps(check, indent=2) + "\n", encoding="utf8")
    print(f"{len(raw)} raw rows, {len(summary)} aggregate cells, {check}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    run(parser.parse_args().out)
