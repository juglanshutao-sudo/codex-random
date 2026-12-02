"""Aggregate a named group's entire count law without materializing allocation vectors."""
import argparse
from collections import defaultdict
from fractions import Fraction as F
import json
from math import ceil
import sys



def group_law(rows, group):
    """Sweep phase past boundary events. Ties transfer simultaneously."""
    group_quota = F(0)
    group_count = 0
    events = defaultdict(int)
    cumulative = F(0)
    previous_selected = False
    found = False
    for index, (_, label, q) in enumerate(rows):
        selected = label == group
        if index and selected != previous_selected and cumulative % 1:
            events[cumulative % 1] += int(selected) - int(previous_selected)
        end = cumulative + q
        if selected:
            found = True
            group_quota += q
            group_count += ceil(end) - ceil(cumulative)
        cumulative = end
        previous_selected = selected
    if not found:
        raise ValueError(f"group {group!r} has no rows")
    distribution = defaultdict(F)
    left = F(0)
    for right, change in sorted(events.items()):
        distribution[group_count] += right - left
        group_count += change
        left = right
    distribution[group_count] += 1-left
    mean = sum(count * mass for count, mass in distribution.items())
    return {
        "group": group, "group_quota": str(group_quota),
        "group_distribution": {str(k): str(p) for k, p in sorted(distribution.items())},
        "group_mean": str(mean),
        "group_variance": str(sum((k-mean)**2 * p for k,p in distribution.items())),
    }


def main():
    from mass_round import load_rows

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="same row JSON as mass_round.py")
    parser.add_argument("--group", required=True)
    args = parser.parse_args()
    try:
        result = group_law(load_rows(args.input), args.group)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"mass-round: {exc}\n")
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
