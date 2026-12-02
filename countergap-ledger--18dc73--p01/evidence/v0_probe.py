"""Four-hour toy problem. Inputs and decisions fixed before the benchmark."""
import json
from fractions import Fraction


def mae(seq, truth):
    return float(sum(abs(a - b) for a, b in zip(seq, truth)) / len(truth))


prior = [1, 3, 7, 1]
shapes = {'repeats': prior, 'peak_moved': [1, 1, 3, 7], 'flat': [3] * 4}
records = {}
for label, truth in shapes.items():
    delta = sum(truth)
    uniform = [Fraction(delta, 4)] * 4
    profile = [Fraction(delta * w, sum(prior)) for w in prior]
    assert sum(uniform) == sum(profile) == delta
    records[label] = {'uniform_mae': mae(uniform, truth), 'profile_mae': mae(profile, truth), 'total': delta}
print(json.dumps(records, indent=2, sort_keys=True))
