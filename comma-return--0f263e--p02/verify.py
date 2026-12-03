"""Independent occurrence-based LP oracle; requires scipy. No graph code reused."""
import json
import math
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from experiment import BUDGETS, corpus, study
from tuning import Chord, parse_score, solve


def oracle(chords, budget, fixed, anchor_index=0):
    # One independent correction variable per note occurrence plus the error bound.
    n = 3*len(chords)+1
    inequalities, rhs, equalities = [], [], []
    bounds = [(None, None)]*(n-1)+[(0., None)]
    first, previous = {}, {}
    for t, chord in enumerate(chords):
        root = 3*t
        bounds[root] = (0., 0.) if t == anchor_index else (-budget, budget)
        third = 3 if chord.minor else 4
        steps = [0, third, 7]
        ratios = [10, 12, 15] if chord.minor else [4, 5, 6]
        current = {(chord.root+s) % 12: root+i for i, s in enumerate(steps)}
        for i, j in ((0, 1), (0, 2), (1, 2)):
            deviation = 1200*math.log2(ratios[j]/ratios[i])-100*(steps[j]-steps[i])
            for sign in (1, -1):
                row = np.zeros(n)
                row[root+j], row[root+i], row[-1] = sign, -sign, -1
                inequalities.append(row)
                rhs.append(sign*deviation)
        for pc, pos in current.items():
            tied = []
            if pc in previous:
                tied.append(previous[pc])
            if (fixed or t == len(chords)-1) and pc in first:
                tied.append(first[pc])
            for earlier in tied:
                row = np.zeros(n)
                row[pos] += 1
                row[earlier] -= 1
                equalities.append(row)
            first.setdefault(pc, pos)
        previous = current
    objective = np.zeros(n)
    objective[-1] = 1.
    lp = linprog(objective, A_ub=inequalities, b_ub=rhs, A_eq=equalities or None,
                 b_eq=np.zeros(len(equalities)) if equalities else None, bounds=bounds, method='highs')
    assert lp.success, lp.message
    return lp.fun


def verify():
    maximum_difference, maximum_gap, count = 0., 0., 0
    for _, chords in corpus():
        for mode in ('adaptive', 'fixed'):
            last = 20.
            for budget in BUDGETS:
                result = solve(chords, budget, mode)
                metrics = result['metrics']
                exact = oracle(chords, budget, mode=='fixed')
                difference = abs(metrics['worst_cents']-exact)
                maximum_difference = max(maximum_difference, difference)
                gap = result['optimality_gap_cents']
                maximum_gap = max(maximum_gap, gap)
                assert difference < 1e-5 and -1e-9 < gap < 1e-5
                assert metrics['max_common_jump_cents'] < 1e-9
                assert metrics['max_return_cents'] < 1e-9
                assert metrics['max_root_cents'] <= budget+1e-8
                assert metrics['worst_cents'] <= last+1e-7
                last = metrics['worst_cents']
                cyc = result['lower_bound_cycle']
                if cyc:
                    assert all(a['v']==b['u'] for a, b in zip(cyc, cyc[1:]+cyc[:1]))
                    lower = -sum(e['base'] for e in cyc)/sum(e['stretch'] for e in cyc)
                    assert abs(lower-result['lower_bound_cents']) < 1e-9
                count += 1
    for tokens in ([], 'C', ['C', 'G'], ['C7'], [17]):
        try:
            parse_score(tokens)
        except ValueError:
            continue
        raise AssertionError(f'should reject {tokens!r}')
    for invalid in (-1, float('nan'), float('inf')):
        try:
            solve(parse_score(['C']), invalid, 'adaptive')
        except ValueError:
            continue
        raise AssertionError('invalid budget accepted')
    for mode in ('fixed', 'adaptive'):
        assert solve(parse_score(['F#', 'Gb']), 0, mode)['metrics']['worst_cents'] < 1e-10
        score = parse_score(['C', 'Am', 'Dm', 'G', 'C'])
        original = solve(score, 8, mode)['metrics']['worst_cents']
        for n in (1, 6, 11):
            shifted = [Chord((c.root+n) % 12, c.minor) for c in score]
            assert abs(original-solve(shifted, 8, mode)['metrics']['worst_cents']) < 1e-6
    with tempfile.TemporaryDirectory() as temp:
        study(temp)
        for item in ('primary.json', 'scores.json', 'frontier.csv', 'example.json'):
            assert (Path(temp)/item).read_bytes() == (Path(__file__).parent/'evidence'/item).read_bytes()
    print(json.dumps(dict(oracle='SciPy HiGHS, independent linear constraints on note occurrences',
                          matched=count, max_oracle_difference_cents=maximum_difference,
                          max_certificate_gap_cents=maximum_gap,
                          controls='invalid inputs, zero error, transposition, cycle closure, budget monotonicity, artifact replay'),
                     indent=2))


if __name__ == '__main__':
    verify()
