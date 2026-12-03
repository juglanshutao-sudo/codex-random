"""Four wires, independent scalar feasibility experiment (V0)."""
from itertools import permutations, product
import json


def failures(inputs, layers):
    bad = []
    for item in inputs:
        row = list(item)
        for layer in layers:
            for left, right in layer:
                row[left], row[right] = sorted((row[left], row[right]))
        if row != sorted(item):
            bad.append(item)
    return bad


if __name__ == "__main__":
    prefix = [[(0, 1), (2, 3)], [(0, 2), (1, 3)]]
    report = {}
    for name, layers in [("broken", prefix), ("fixed", prefix + [[(1, 2)]])]:
        binary = failures(product((0, 1), repeat=4), layers)
        numeric = failures(permutations(range(4)), layers)
        report[name] = {"failed_of_16": ["".join(map(str, v)) for v in binary],
                        "permutation_failures_of_24": len(numeric)}
    print(json.dumps(report, indent=2))
