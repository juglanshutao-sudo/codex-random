"""Run the complete six-row order sensitivity study; optional raw CSV per ordering."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as F
from itertools import permutations
import json
from pathlib import Path

from group_sweep import group_law
from mass_round import analyze, fraction_map

ROWS = [(str(i), "A" if i in (1,5,7) else "B", F(i,12))
        for i in (1,2,3,5,6,7)]


def study():
    """Every permutation has the same labeled quota vector and subset."""
    for order in permutations(ROWS):
        sweep = group_law(order, "A")
        report = analyze(order, "A")
        exact = report["systematic"]
        assert sweep["group_distribution"] == exact["group_distribution"]
        yield {
            "order": " ".join(row[0] for row in order),
            "variance": sweep["group_variance"],
            "baseline_group_error": report["largest_remainder"]["group_error"],
            "baseline_ss_error": report["largest_remainder"]["sum_squared_error"],
            "systematic_mean_ss_error": exact["mean_sum_squared_error"],
            "group_distribution": json.dumps(sweep["group_distribution"], sort_keys=True),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="write one record for each tested permutation")
    args = parser.parse_args()
    results = list(study())
    if args.csv:
        with args.csv.open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=results[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(results)
    histogram = Counter(F(row["variance"]) for row in results)
    print(json.dumps({
        "permutations": len(results),
        "row_quota": {label:str(q) for label,_,q in ROWS},
        "selected_group": ["1","5","7"],
        "variance_order_counts": fraction_map(histogram),
        "minimum_example": next(r for r in results if F(r["variance"]) == min(histogram)),
        "maximum_example": next(r for r in results if F(r["variance"]) == max(histogram)),
    }, indent=2))


if __name__ == "__main__":
    main()
