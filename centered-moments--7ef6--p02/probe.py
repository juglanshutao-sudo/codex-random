"""Registered V0 probe; preserve stdout as evidence/v0.json."""
import json
from fractions import Fraction as Q
from moments import analyze, merge, summarize, State, source_sample


def main():
    a, b = summarize([0., 0.]), summarize([4., 4.])
    result = {"empty_left": merge(State(), a) == a, "empty_right": merge(a, State()) == a,
              "between_group_m2": merge(a,b).m2, "offset": 10**9, "seed": 0}
    for order in ("sorted", "shuffled"):
        report = analyze(source_sample(0, 257, Q(10**9)), order)
        result[order] = {"reference": report["reference_exact"], "methods": report["methods"]}
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
