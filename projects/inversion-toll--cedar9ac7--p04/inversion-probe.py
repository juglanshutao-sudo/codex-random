"""V0: verify the predicted charge against every permutation of a weighted batch."""
from itertools import permutations

jobs = ((8, 2), (1, 1), (2, 2))

def cost(order):
    weighted_completion = elapsed = 0
    for duration, weight in order:
        elapsed += duration
        weighted_completion += elapsed * weight
    return weighted_completion

def charge(order):
    return sum(max(0, p * v - q * w)
               for i, (p, w) in enumerate(order) for q, v in order[i+1:])

opt = min(cost(order) for order in permutations(jobs))
for order in permutations(jobs):
    assert charge(order) == cost(order) - opt
    print(order, 'cost', cost(order), 'optimal', opt, 'inversion toll', charge(order))
