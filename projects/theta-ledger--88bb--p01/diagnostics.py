"""Count observed zero estimates and distinguish a missed intersection from a true zero."""
import argparse
import csv
from collections import Counter
from pathlib import Path


def classify(rows):
    groups = {}
    for r in rows:
        key = r["case"], int(r["k"]), r["method"]
        count = groups.setdefault(key, Counter())
        count["trials"] += 1
        positive = float(r["truth"]) > 0
        count["positive_trials"] += positive
        zero = float(r["estimate"]) == 0
        count["missed"] += zero and positive
        count["correct_zeros"] += zero and not positive
    for (name, k, method), count in groups.items():
        denominator = count["positive_trials"]
        yield dict(case=name, k=k, method=method, **count,
                   false_zero_given_positive=count["missed"]/denominator if denominator else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.report.exists() and args.report.samefile(args.trials):
        parser.error("report and trials refer to the same file")
    with args.trials.open(newline="") as f:
        result = list(classify(csv.DictReader(f)))
    with args.report.open("w", newline="") as f:
        writer = csv.DictWriter(f, result[0].keys())
        writer.writeheader()
        writer.writerows(result)


if __name__ == "__main__":
    main()
