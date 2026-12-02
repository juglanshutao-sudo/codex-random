"""Compute paired statistics directly from the retained trial file."""
import csv
import sys
from statistics import median


def main(path):
    with open(path, newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    lookup = {}
    for row in rows:
        key = (row["profile"], int(row["n"]), int(row["seed"]), int(row["slots"]),
               row["estimate"], row["method"])
        if key in lookup:
            raise ValueError(f"duplicate trial {key}")
        lookup[key] = int(row["actual_replay"])
    uniform = [key for key in lookup if key[0] == "uniform" and key[-1] == "static"]
    ties = sum(lookup[k] == lookup[(*k[:-1], "periodic")] for k in uniform)
    print(f"Trial rows: {len(rows)}")
    print(f"H1 uniform static = periodic: {ties}/{len(uniform)}")
    print("Burst median paired replay reduction relative to periodic (%):")
    print("slots   quantile    static   bisection    nested")
    for slots in (1, 2, 4):
        keys = [k for k in lookup if k[0] == "burst" and k[3:] == (slots, "actual", "periodic")]
        gains = {}
        for method in ("quantile", "static", "bisection", "nested"):
            gains[method] = [100 * (1 - lookup[(*k[:-1], method)] / lookup[k]) for k in keys]
        print(f"{slots:5d}" + "".join(f"{median(vals):10.2f}" for vals in gains.values()))
        if slots == 2:
            group = gains["static"]
            print(f"H2 matched burst chains: n={len(group)}, median={median(group):.2f}%,"
                  f" min={min(group):.2f}%, max={max(group):.2f}%")
    unique = {}
    for row in rows:
        if (row["profile"], row["slots"], row["estimate"], row["method"]) == ("burst", "2", "actual", "static"):
            key = ("burst", int(row["n"]), int(row["seed"]), 2, "actual")
            unique[(int(row["n"]), int(row["burst_start"]))] = 100 * (
                1 - lookup[(*key, "static")] / lookup[(*key, "periodic")])
    counts = [sum(n == k[0] for k in unique) for n in (24, 48, 64)]
    print(f"Distinct profiles by length: {counts}; one-per-profile median={median(unique.values()):.2f}%")
    u = ("uniform", 64, 0, 2, "actual")
    a, b = lookup[(*u, "static")], lookup[(*u, "nested")]
    print(f"H3 n=64 B=2 uniform: static={a}, nested={b}, reduction={100*(1-b/a):.2f}%")
    shifted = [k for k in lookup if k[4:] == ("shifted", "static")]
    for method in ("static", "nested"):
        changes = [100 * (lookup[(*k[:5], method)] / lookup[(*k[:4], "actual", "periodic")] - 1)
                   for k in shifted]
        print(f"Shifted {method} versus periodic: worse={sum(x>0 for x in changes)}/{len(changes)},"
              f" median work change={median(changes):+.2f}%, worst={max(changes):+.2f}%")
    print("Largest shifted-static penalty by paired ratio:")
    key = max(shifted, key=lambda k: lookup[k] / lookup[(*k[:4], "actual", "periodic")])
    actual = (*key[:4], "actual")
    print(f"n={key[1]}, seed={key[2]}, static-shifted={lookup[key]},"
          f" static-informed={lookup[(*actual, 'static')]}, periodic={lookup[(*actual, 'periodic')]}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python summarize.py PATH_TO_TRIALS_CSV")
    main(sys.argv[1])
