"""Read the saved grid and print a signed latency-difference map in under a second."""
import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path(__file__).resolve().parent / "evidence/v1")
    args = parser.parse_args()
    with (args.results / "grid.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    print("Two servers | change in mean response (race minus single)")
    print("Rows: offered baseline load; columns: replica service correlation\n")
    print(" load     c=0    c=.25    c=.50   c=1.00")
    for load in sorted({float(row["rho"]) for row in rows}):
        cell = sorted((row for row in rows if float(row["rho"]) == load),
                      key=lambda row: float(row["corr"]))
        labels = [f'{float(r["delta_mean"]):+.3f}' if r["delta_mean"] else "no SS"
                  for r in cell]
        print(f"{load:5.2f}" + "".join(f"{value:>8}" for value in labels))
    print("\nNegative values are faster under racing. no SS = no stationary response.")
    extreme = next(r for r in rows if float(r["rho"]) == .8 and float(r["corr"]) == 1)
    print("At load .80 with identical copies, unfinished jobs grow from "
          f'{float(extreme["race_outstanding_mid"]):.0f} to '
          f'{float(extreme["race_outstanding_end"]):.0f} across the two checkpoints.')


if __name__ == "__main__":
    main()
