"""Verify the V4 output change against frozen V3 descriptive statistics."""
import argparse
import csv
from pathlib import Path
import numpy as np


def audit(previous, current):
    for name in ("grid_cost.csv","pair_cost.csv"):
        with (previous/name).open() as old, (current/name).open() as new:
            old_rows, new_rows = list(csv.DictReader(old)), list(csv.DictReader(new))
        if len(old_rows) != len(new_rows):
            raise ValueError("row count changed")
        missing, newly_cleared = 0, 0
        for a,b in zip(old_rows,new_rows):
            expected = a.copy()
            if a["law"]=="t6" and a["cost"].startswith("matrix"):
                missing += 1
                newly_cleared += bool(a["mean_low"] or a["mean_high"])
                expected.update(mean_low="",mean_high="")
            if expected != b:
                raise ValueError(f"Unexpected change in {name} at {a}")
        print(name, "verified rows", len(old_rows), "t6 matrix rows without interval", missing,
              "previously nonempty intervals removed", newly_cleared)
    with np.load(previous/"grid_cost.npz") as a, np.load(current/"grid_cost.npz") as b:
        assert set(a.files)==set(b.files)
        for name in a.files:
            np.testing.assert_array_equal(a[name],b[name])
            print(name,b[name].shape,"exact")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path)
    parser.add_argument("current",type=Path)
    args=parser.parse_args()
    audit(args.previous,args.current)
