"""Certify a minimum-variance order for one named group's one-shot total."""
import argparse
from fractions import Fraction as F
import json

from group_sweep import group_law
from mass_round import load_rows


def certify(rows, group):
    before = group_law(rows, group)
    # Stable partitions preserve the relative order within each side.
    reordered = [r for r in rows if r[1] == group] + [r for r in rows if r[1] != group]
    after = group_law(reordered, group)
    f = F(after["group_quota"]) % 1
    lower_bound = f * (1-f)
    if F(after["group_variance"]) != lower_bound:
        raise ArithmeticError("constructed order missed its lower bound")
    return {
        "group": group, "original": before, "reordered": after,
        "reordered_ids": [r[0] for r in reordered],
        "minimum_possible_variance": str(lower_bound),
        "variance_reduction": str(F(before["group_variance"]) - lower_bound),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="same JSON row array as mass_round.py")
    parser.add_argument("--group", required=True)
    args = parser.parse_args()
    try:
        result = certify(load_rows(args.input), args.group)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"mass-round: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
