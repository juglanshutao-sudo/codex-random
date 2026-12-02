"""Independent small-graph reference based on enumeration of trees and separating forests."""
import argparse
import csv
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path


def forest_resistance(data, removed=None):
    edges = [(u, v, Fraction(r)) for name, u, v, r in data["edges"] if name != removed]
    s, t = data["source"], data["sink"]
    component = {s}
    stack = [s]
    while stack:
        u = stack.pop()
        for left, right, _ in edges:
            if left != u and right != u:
                continue
            other = right if left == u else left
            if other not in component:
                component.add(other)
                stack.append(other)
    if t not in component:
        return None
    edges = [e for e in edges if e[0] in component]

    def sum_weights(size, separate):
        total = Fraction(0)
        for subset in combinations(edges, size):
            group = {v: v for v in component}
            weight = Fraction(1)
            for u, v, r in subset:
                left, right = group[u], group[v]
                if left == right:
                    break
                group = {key: left if label == right else label for key, label in group.items()}
                weight /= r
            else:
                if not separate or group[s] != group[t]:
                    total += weight
        return total

    trees = sum_weights(len(component) - 1, False)
    forests = sum_weights(len(component) - 2, True)
    return forests / trees


def audit(folder):
    cases = json.loads((folder / "circuits.json").read_text(encoding="utf-8"))
    with (folder / "predictions.csv").open(newline="", encoding="utf-8") as stream:
        controls = [row for row in csv.DictReader(stream) if row["group"] == "added_control"]
    checks = []
    for row in controls:
        data = cases[row["case"]]
        before = forest_resistance(data)
        after = forest_resistance(data, row["edge"])
        assert before == Fraction(row["before_ohm"]) and after == Fraction(row["after_ohm"])
        assert after - before == Fraction(row["predicted_delta_ohm"])
        checks.append((row["case"], row["edge"], before, after, after - before))
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print("case,deleted_edge,forest_before_ohm,forest_after_ohm,forest_delta_ohm")
    for result in audit(args.folder):
        print(*result, sep=",")
