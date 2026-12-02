"""Run the predeclared paired synthetic panel and print raw JSONL to stdout."""
import argparse
from collections import Counter
import json
import random
import sys
from shelf import solve


def scenario(seed, ample, strict):
    rng = random.Random(seed)
    opening = rng.randint(2, 4) + 4 * ample
    lots = [{"id": "A", "arrival": 0, "expiry": rng.randint(2, 5), "qty": opening},
            {"id": "B", "arrival": rng.randint(0, 1), "expiry": rng.randint(3, 6), "qty": rng.randint(1, 4)},
            {"id": "C", "arrival": rng.randint(1, 2), "expiry": rng.randint(4, 7), "qty": rng.randint(1, 4)}]
    orders = []
    for i in range(8):
        day = i // 2
        orders.append({"id": f"O{i}", "day": day, "qty": rng.randint(1, 4),
                       "life": rng.randint(0, 2) + (2 if strict and day >= 1 else 0)})
    return {"lots": lots, "orders": orders}


def metrics(result):
    return [result["missed_orders"], result["expired_units"]]


def run(summary):
    groups = {}
    for ample in (False, True):
        for strict in (False, True):
            key = f"{'ample' if ample else 'tight'}-{'strict' if strict else 'relaxed'}"
            counts = Counter()
            for seed in range(200):
                data = scenario(seed, ample, strict)
                solution = solve(data)
                fefo, reserve = (metrics(solution[p]) for p in ("fefo", "reserve_1"))
                front = [metrics(row) for row in solution["frontier"]]
                counts["n"] += 1
                counts["fefo_dominated"] += int(fefo not in front)
                counts["reserve_dominated"] += int(reserve not in front)
                for i, name in enumerate(("missed", "waste")):
                    counts["sum_fefo_" + name] += fefo[i]
                    counts["sum_reserve_" + name] += reserve[i]
                    change = "lower" if reserve[i] < fefo[i] else "higher" if reserve[i] > fefo[i] else "equal"
                    counts["reserve_" + change + "_" + name] += 1
                if not summary:
                    print(json.dumps({"seed": seed, "group": key, "scenario": data, "fefo": fefo,
                                      "reserve": reserve, "frontier": front}, separators=(",", ":")))
            groups[key] = counts
    if summary:
        print(json.dumps(groups, sort_keys=True, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--summary", action="store_true")
    run(cli.parse_args().summary)
