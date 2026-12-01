"""Compare split evaluations on identical intervals; output deterministic CSV."""
import csv
import sys
from prefix import interval_solution


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("family", "symbols", "full_splits", "monotone_splits", "identical_tree"))
    for n in (16, 32, 64, 128, 256):
        for family, weights in (("flat", [1]*n), ("ramp", list(range(1,n+1))),
                                ("single_peak", [1000 if i == n//2 else 1 for i in range(n)])):
            full, all_splits = interval_solution(weights, bounded=False)
            bounded, tested_splits = interval_solution(weights)
            if full != bounded:
                raise RuntimeError(f"tree differs for {family} with {n} symbols")
            writer.writerow((family, n, all_splits, tested_splits, "yes"))


if __name__ == "__main__":
    main()
