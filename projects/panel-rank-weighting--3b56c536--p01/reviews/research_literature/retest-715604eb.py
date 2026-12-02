"""Run from the frozen P01 project directory. Consumes its profiles and trial file."""
from collections import Counter
from csv import DictReader
from fractions import Fraction
from itertools import combinations, permutations
from math import lcm
from pathlib import Path
from statistics import mean
import sys
sys.path.insert(0, str(Path.cwd()))
from panel import simulate, analyze

labels = "ABCDE"
pairs = list(combinations(labels, 2))
def bits(rank):
    return sum(1 << i for i,(a,b) in enumerate(pairs) if rank.index(a) < rank.index(b))

universe = [("".join(p), bits(p)) for p in permutations(labels)]
rows = list(DictReader(open("evidence/trials.csv")))
stats = {}
for row in rows:
    sizes,regime = row['cell'].split('_')
    profile = simulate(int(row['seed']), [int(x) for x in sizes.split('-')], regime)
    ballots = profile['ballots']
    n_g = Counter(b['group'] for b in ballots)
    denom = lcm(*n_g.values())
    truth = tuple(profile['truth'])
    assert row['truth'] == ''.join(truth)
    fit = analyze(profile)
    for mode in ('group','ballot'):
        weights = Counter()
        for b in ballots:
            weights[bits(b['order'])] += denom // n_g[b['group']] if mode == 'group' else 1
        costs = [(sum(weight * (v ^ r).bit_count() for v,weight in weights.items()),p) for p,r in universe]
        opt = min(c for c,_ in costs)
        optimal_orders = [p for c,p in costs if c == opt]
        winners = sorted({p[0] for p in optimal_orders})
        assert ''.join(winners) == row[f'{mode}_winners']
        assert min(optimal_orders) == row[f'{mode}_witness']
        assert Fraction(truth[0] in winners,len(winners)) == Fraction(row[f'{mode}_credit'])
        distances = [(bits(truth)^bits(p)).bit_count() for p in optimal_orders]
        assert int(row[mode+'_optimal_count']) == fit[mode]['optimal_orders'] == len(optimal_orders)
        assert [int(row[mode+'_min_distance']), int(row[mode+'_max_distance'])] == fit[mode]['optimal_truth_distance_range'] == [min(distances),max(distances)]
        assert fit[mode]['optimal_orders_by_first'] == {c:sum(p[0]==c for p in optimal_orders) for c in labels}
        stats.setdefault((row['cell'],mode), []).append((min(distances), max(distances)))
print('Recomputed all counts, per-head counts, truth-distance extrema, winners, witness and tie credit for',len(rows),'profiles x 2 rules x 120 enumerated orders')
for key, spans in stats.items():
    print(key, 'distance ambiguous',sum(lo!=hi for lo,hi in spans),'min/max mean',round(mean(x[0] for x in spans),4),round(mean(x[1] for x in spans),4))
