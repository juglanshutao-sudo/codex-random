"""Enumerate all four-vertex graphs on four prescribed placements."""
from collections import Counter
from itertools import combinations
import json

from hinge import analyze
from rigidity import rank, rigidity_matrix
from verify_braces import check_state


def run():
    layouts = {
        "square": [(0, 0), (2, 0), (2, 2), (0, 2)],
        "flat_distinct": [(0, 0), (1, 0), (2, 0), (3, 0)],
        "three_collinear": [(0, 0), (1, 0), (2, 0), (0, 2)],
        "one_coincident_pair": [(0, 0), (0, 0), (2, 0), (0, 2)],
    }
    edges = list(combinations(range(4), 2))
    report = {}
    for name, points in layouts.items():
        totals = Counter(generic_only=0, realized_only=0)
        for mask in range(1 << len(edges)):
            bars = [edge for i, edge in enumerate(edges) if mask & (1 << i)]
            pending = [edge for i, edge in enumerate(edges) if not mask & (1 << i)]
            model = {"vertices": {str(i): list(xy) for i, xy in enumerate(points)},
                     "bars": [list(map(str, e)) for e in bars],
                     "candidates": [list(map(str, e)) for e in pending]}
            state = analyze(model)["original"]
            totals["models"] += 1
            totals["proofs_verified"] += check_state(state)
            for option, edge in zip(state["brace_options"], pending):
                direct = rank(rigidity_matrix(points, bars + [edge]), 8) - state["realized_rank"]
                if direct != option["realized_gain"]:
                    raise ValueError((name, mask, edge, direct, option))
                totals["direct_rank_checks"] += 1
                totals[option["realized_proof"]["kind"]] += 1
                if option["generic_gain"] > direct:
                    totals["generic_only"] += 1
                elif option["generic_gain"] < direct:
                    totals["realized_only"] += 1
        report[name] = {"points": points, **dict(sorted(totals.items()))}
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
