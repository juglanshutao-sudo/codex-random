"""Retain the independent review's large-offset and tie challenges as replayable witnesses."""
from itertools import combinations
import json
from random import Random

from step_budget import solve
from test_step_budget import direct_sse

rng = Random(99185)
checked = ties = 0
for n in range(1, 10):
    for _ in range(18):
        samples = [10**30 + rng.randint(-4, 4) for _ in range(n)]
        for k in range(1, n + 1):
            scores = [direct_sse(samples, (*cuts, n)) for cuts in combinations(range(1, n), k-1)]
            result = solve(samples, k, 'exact')
            expected = min(scores)
            if expected != result.sse or direct_sse(samples, result.ends) != expected:
                raise ValueError(f"failed on {samples}, k={k}")
            checked += 1
            ties += scores.count(expected) > 1
print(json.dumps(dict(cases=checked, multiple_optima=ties)))
