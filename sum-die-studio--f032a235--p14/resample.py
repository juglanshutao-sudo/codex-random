"""Conditional-on-design bootstrap of independent rounds within roll-count strata."""
from collections import defaultdict
from math import ceil, floor
import random

from diagnostics import modes
from die import tables
from math import exp


def quantiles(values):
    ordered = sorted(values)
    result = {}
    for q in (.025, .5, .975):
        pos = (len(ordered)-1) * q
        left, right = floor(pos), ceil(pos)
        result[str(q)] = ordered[left] + (pos-left)*(ordered[right]-ordered[left])
    return result


def bootstrap(rows, rolls, total, repeats, seed):
    if repeats < 2:
        raise ValueError("at least two bootstrap replicates required")
    strata = defaultdict(list)
    for row in rows:
        strata[row[1]].append(row)
    rng = random.Random(seed)
    samples = []
    for replicate in range(1, repeats+1):
        sample = []
        for _, group in sorted(strata.items()):
            sample.extend(rng.choices(group, k=len(group)))
        result = modes(sample, rolls)
        candidates = result["candidates"]
        predictions = [c["predictions"][total-rolls] for c in candidates]
        default = exp(tables(result["default_p"], rolls)[rolls][total])
        samples.append(dict(replicate=replicate, observed=result["observed"], default=default,
                            low=min(predictions), high=max(predictions), candidates=len(candidates),
                            converged_representatives=sum(c["converged"] for c in candidates)))
    return dict(rolls=rolls, total=total, seed=seed, repeats=repeats,
                strata=[dict(rolls=n, records=len(group)) for n,group in sorted(strata.items())],
                quantiles={k: quantiles([r[k] for r in samples]) for k in ("default","low","high")},
                replicates=samples)
