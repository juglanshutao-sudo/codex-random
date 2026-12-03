"""Check the promotion-only hypothesis before building the branching solver."""
import json
from collections import Counter
from itertools import product
from oracle4 import MATES, STATES, distances, stable, unpack


def promotion_cost(rows, mates):
    choices = []
    for row, partner in zip(rows, mates):
        at = row.index(partner)
        variants = []
        for new_at in range(at + 1):
            variant = row[:new_at] + (partner,) + row[new_at:at] + row[at+1:]
            variants.append((at-new_at, variant))
        choices.append(variants)
    return min(sum(cost for cost, row in choiceset)
               for choiceset in product(*choices)
               if stable(tuple(row for cost, row in choiceset), mates))


if __name__ == '__main__':
    histogram = Counter()
    for mates in MATES:
        unrestricted = distances([mates])
        for state in STATES:
            got = promotion_cost(unpack(state), mates)
            if got != unrestricted[state]:
                raise RuntimeError((state, mates, got, unrestricted[state]))
            histogram[got] += 1
    print(json.dumps(dict(fixed_matching_cases=sum(histogram.values()),
                          matched_distances=dict(sorted(histogram.items())),
                          mismatches=0), indent=2))
