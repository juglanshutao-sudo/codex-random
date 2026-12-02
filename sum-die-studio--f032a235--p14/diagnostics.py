"""Finite-start comparisons for six-sided IID sum observations."""
from collections import Counter
import math

from die import fit, optimize, tables

OBJECTIVE_GAP = 1e-7
TV_MIN = .01


def modes(rows, rolls, baseline=None):
    freq = Counter((n, s) for _, n, s in rows)
    size = len(rows)
    baseline = fit(rows) if baseline is None else baseline
    runs = list(baseline["runs"])
    for index in range(3):
        p = [.05] * 6
        p[index] = p[5-index] = .4
        runs.append(optimize(tuple(p), freq, size))
    order = sorted(range(len(runs)), key=lambda i: -runs[i]["objective"])
    top = runs[order[0]]["objective"]
    candidates = []
    for i in order:
        run = runs[i]
        gap = (top - run["objective"]) / size
        if gap > OBJECTIVE_GAP:
            break
        close = next((c for c in candidates if sum(abs(x-y) for x,y in zip(c["p"],run["p"]))/2 < TV_MIN), None)
        if close is not None:
            close["starts"].append(i)
            continue
        grid = tables(run["p"], max(rolls, max(n for n,_ in freq)))
        candidates.append(dict(starts=[i], p=run["p"], objective=run["objective"],
                               gap_per_record=gap, converged=run["converged"],
                               log_likelihood=math.fsum(f*grid[n][s] for (n,s),f in freq.items()),
                               predictions=[math.exp(grid[rolls][s]) for s in range(rolls,6*rolls+1)]))
    outcomes = []
    for j, s in enumerate(range(rolls, 6*rolls+1)):
        predictions = [c["predictions"][j] for c in candidates]
        outcomes.append(dict(total=s, training_count=freq[rolls,s],
                             minimum=min(predictions), maximum=max(predictions)))
    return dict(records=size, rolls=rolls, default_start=baseline["selected"],
                default_p=baseline["p"], starts_tried=len(runs), gap_per_record=OBJECTIVE_GAP,
                distinct_tv=TV_MIN, candidates=candidates, outcomes=outcomes,
                observed=[dict(rolls=n,total=s,count=f) for (n,s),f in sorted(freq.items())])
