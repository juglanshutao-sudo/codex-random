"""Run same-size sensitivity analysis on exactly the V1 design rows."""
import argparse
import csv
from fractions import Fraction as F
from pathlib import Path

from compass import matched


def run(grid_path, output):
    with grid_path.open() as source, output.open("w", newline="") as dest:
        writer = None
        for row in csv.DictReader(source):
            n, alpha = int(row["n"]), F(row["alpha"])
            probs = tuple(F(row[key]) for key in ("E","N","W","S"))
            for label, stats in zip(("D","A"), matched(n, alpha, probs)):
                result = {key: row[key] for key in ("n", "alpha", "h", "q", "E", "N", "W", "S")}
                result.update(statistic=label, **stats)
                if writer is None:
                    writer = csv.DictWriter(dest, fieldnames=result)
                    writer.writeheader()
                writer.writerow(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grid", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.grid, args.output)
