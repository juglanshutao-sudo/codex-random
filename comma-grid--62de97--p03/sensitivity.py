"""Post-review search-domain audit for the frozen 81/80 experiment."""
import json
import math
from fractions import Fraction
from grid import HERE, MICRO, dot, experiment, metrics, monzo, read_palette


def search_certificate(n, palette, incumbent):
    """Every val that can tie or improve on incumbent occurs in this interval."""
    # For 3/2 the step index is a-N. Bound the real error before rounding
    # by the integer incumbent / weight + half a microcent. The rational
    # log enclosure uses only exact integer powers.
    assert 2**1584 < 3**1000 < 2**1585
    weights = dict(palette)
    tolerance = Fraction(incumbent, weights[Fraction(3, 2)]) + Fraction(1, 2)
    slack = n*tolerance / (1200*MICRO)
    lo = math.ceil(Fraction(1584*n, 1000) - slack)
    hi = math.floor(Fraction(1585*n, 1000) + slack)
    scored = []
    for a in range(lo, hi+1):
        val = (n, a, 4*(a-n))
        steps = [dot(val, monzo(r)) for r,_ in palette]
        score, _ = metrics(n, palette, steps)
        scored.append((score, val))
    score, val = min(scored)
    return dict(a_min=lo, a_max=hi, candidates=len(scored), best_val=val,
                minimum_microcents=score[0], weighted_sse=score[1])


def run():
    palette = read_palette(HERE/'intervals.csv')
    records = []
    nested = []
    for n in range(1, 73):
        sensitivity = {}
        for r in (0,1,2,4,8):
            trial = experiment(n, r, Fraction(81,80), palette)
            result = trial['methods'][-1] if trial['feasible'] else None
            sensitivity[r] = dict(feasible=trial['feasible'],
                                  minimum_microcents=result['max_weighted_microcents'] if result else None)
            if r == 2:
                chosen = result
                prime = trial['methods'][1]['val']
        certificate = search_certificate(n,palette,chosen['max_weighted_microcents'])
        records.append(dict(edo=n, radius_results=sensitivity, certificate=certificate,
                            radius2_val=chosen['val'], centre=prime))
        if n % 2 == 0:
            before = records[n//2-1]
            witness = tuple(2*k for k in before['radius2_val'])
            r_needed = max(abs(x-y) for x,y in zip(witness, prime))
            nested.append(dict(before=n//2, after=n, scaled_val=witness,
                               required_radius=r_needed, inside_radius2=r_needed<=2,
                               old_microcents=before['radius_results'][2]['minimum_microcents'],
                               new_microcents=chosen['max_weighted_microcents']))
    return dict(records=records, nested=nested)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
