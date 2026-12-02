"""Exact small-sample reverse-product probe, independent of the V1 implementation."""
from fractions import Fraction
from itertools import groupby
import json


def steps(readings):
    remaining, mass = len(readings), Fraction(1)
    result = []
    for threshold, group in groupby(sorted(readings, reverse=True), key=lambda item: item[0]):
        observations = list(group)
        events = sum(d for _, d in observations)
        before = mass
        mass *= Fraction(remaining-events, remaining)
        result.append([threshold, remaining, events, str(before), str(mass)])
        remaining -= len(observations)
    return result


example = [(1, False), (1, True), (2, True)]
assert steps(example) == [[2, 3, 1, '1', '2/3'], [1, 2, 1, '2/3', '1/3']]
print(json.dumps({"observations": example, "columns": ["value","at_risk","detected","F(x)","F(x-)"], "steps": steps(example)}, indent=2))
