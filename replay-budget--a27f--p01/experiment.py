"""Print deterministic matched decision/run observations as CSV."""
import csv
import random
import sys
from replay import compare
from planner import METHODS


def cases():
    for n in (24, 48, 64):
        yield "uniform", n, 0, -1, [1] * n
        for seed in range(20260701, 20260713):
            width = max(2, n // 8)
            start = random.Random(seed).randrange(n - width + 1)
            weights = [20 if start <= i < start + width else 1 for i in range(n)]
            yield "burst", n, seed, start, weights


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("profile", "n", "seed", "burst_start", "slots", "estimate", "method",
                     "primal", "predicted_replay", "actual_replay", "peak", "saves", "loads", "gradient"))
    for profile, n, seed, start, weights in cases():
        for slots in (0, 1, 2, 4, n - 1):
            scenarios = [("actual", weights, METHODS)]
            if profile == "burst" and slots == 2:
                half = n // 2
                scenarios.append(("shifted", weights[half:] + weights[:half], ("static", "nested")))
            for forecast, estimate, methods in scenarios:
                for method in methods:
                    r = compare(weights, estimate, slots, method, False)
                    writer.writerow((profile, n, seed, start, slots, forecast, method,
                                     r["primal"], r["predicted_replay"], r["replay"], r["peak"],
                                     r["saves"], r["loads"], format(r["gradient"], ".13g")))


if __name__ == "__main__":
    main()
