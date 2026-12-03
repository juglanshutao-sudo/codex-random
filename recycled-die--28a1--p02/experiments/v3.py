"""Calibrate real traces against full B=14 tapes and compute a 1% budget census."""
import csv
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from die import analyze, distribution, tail, trace
from experiments.v0 import trial


def check_traces(n, method, budget):
    """Visit both children of every live prefix, aggregate all suffix completions."""
    faces = Counter()
    stops = Counter()
    live = ['']
    for depth in range(budget + 1):
        children = []
        for bits in live:
            record = trace(n, depth, bits, method)
            face = record['face']
            if face is None:
                children.extend([bits + '0', bits + '1'])
            else:
                assert record['used'] == depth
                faces[face] += 1 << (budget - depth)
                stops[depth] += 1 << (budget - depth)
        remaining = len(children) // 2
        result = distribution(n, depth, method)
        assert Fraction(remaining, 1 << depth) == result['timeout']
        assert [Fraction(faces[i], 1 << budget) for i in range(n)] == result['faces']
        assert Fraction(stops[depth], 1 << budget) == result['stopped_by_depth'][depth]
        live = children
    oracle = trial(n, budget, method == 'fdr')
    assert [faces[i] for i in range(n)] == oracle['face_counts']
    assert dict(stops) == oracle['stopped_at_depth']
    assert remaining == oracle['timeout_count']


def first_budget(n, method):
    return next(b for b in range(257) if tail(n, b, method) <= Fraction(1, 100))


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('n preperiod period fdr_mean block_mean saved_fraction min_B_1pct_fdr min_B_1pct_block tapes_per_method budgets_checked'.split())
    for n in range(1, 65):
        for method in ('block', 'fdr'):
            check_traces(n, method, 14)
        result = analyze(n, 14, '')
        cycle = result['cycle']
        writer.writerow([n, cycle['prefix'], cycle['period'], cycle['mean'],
                         result['methods']['block']['expected_low'], result['exact_saved_fraction'],
                         first_budget(n, 'fdr'), first_budget(n, 'block'), 1 << 14, 15])
