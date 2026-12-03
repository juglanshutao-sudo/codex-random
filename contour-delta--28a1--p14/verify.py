"""Reproducible V1 comparative experiments. External dependency: fonttools."""
import argparse
import csv
from fractions import Fraction
from itertools import combinations
import json
from math import hypot, isclose
from pathlib import Path
from random import Random
import sys

import fontTools
from fontTools.varLib.iup import iup_contour, iup_contour_optimize
from contour import analyze, mask
from iup import infer, optimize


def external_error(p, d, indices):
    out = iup_contour(mask(d, indices), p)
    return max(hypot(a-u, b-v) for (a, b), (u, v) in zip(out, d))


def subset_oracle(p, d, tolerance, allowed):
    """Scan every subset. Reference reconstruction comes from independently installed fontTools."""
    viable = []
    masks = 0
    for size in range(len(allowed) + 1):
        for s in combinations(sorted(allowed), size):
            masks += 1
            if external_error(p, d, s) <= tolerance + 1e-10:
                viable.append(s)
    if not viable:
        return None, masks
    optimum = [s for s in viable if len(s) == len(viable[0])]
    common = sorted(set.intersection(*(set(s) for s in optimum)))
    return dict(anchors=list(optimum[0]), mandatory=common, solutions=len(optimum)), masks


def greedy(p, d, tolerance):
    kept = list(range(len(d)))
    while True:
        for vertex in kept:
            trial = [v for v in kept if v != vertex]
            if external_error(p, d, trial) <= tolerance + 1e-10:
                kept = trial
                break
        else:
            return kept


def verification():
    rng = Random(27914)
    masks = transforms = points = issues = greedy_losses = 0
    greedy_example = None
    fonttools_example = None
    for k in range(160):
        n = rng.randint(1, 8)
        p = [(rng.randrange(5), rng.randrange(6)) for _ in range(n)]
        tol = rng.randrange(6)
        if k % 4 == 0:
            d = [(x*2, y-3) for x, y in p]
        elif k % 4 == 1:
            d = [(rng.choice((-3, 6)), rng.choice((1, 5))) for _ in p]
        elif k % 4 == 2:
            d = [(2, 4)] * n
        else:
            d = [(rng.randint(-8, 8), rng.randint(-5, 5)) for _ in p]
        idx = [i for i in range(n) if rng.random() < .5]
        given = mask(d, idx)
        out = infer(p, given)
        ext = iup_contour(given, p)
        for row, ref in zip(out, ext):
            assert all(isclose(v, e, abs_tol=1e-10) for v, e in zip(row['delta'], ref)), (k, row, ref)
            points += 1
        for allowed in (list(range(n)), idx):
            expected, total = subset_oracle(p, d, tol, allowed)
            computed = optimize(p, d, Fraction(tol), allowed)
            assert computed == expected, (k, expected, computed)
            masks += total
        opt = optimize(p, d, Fraction(tol))
        count = len(opt['anchors'])
        for pp, dd in [([(x+400, y-600) for x, y in p], d),
                       (p[1:] + p[:1], d[1:] + d[:1]), (p[::-1], d[::-1])]:
            alt = optimize(pp, dd, Fraction(tol))
            assert (len(alt['anchors']), alt['solutions']) == (count, opt['solutions'])
            transforms += 1
        naive = greedy(p, d, tol)
        if len(naive) > count:
            greedy_losses += 1
            if greedy_example is None:
                greedy_example = dict(coords=p, deltas=d, tolerance=tol, greedy=naive, optimum=opt)
        baseline = iup_contour_optimize(d, p, tol)
        bt = [i for i, value in enumerate(baseline) if value is not None]
        if len(bt) != count or external_error(p, d, bt) > tol+1e-10:
            issues += 1
            if fonttools_example is None:
                fonttools_example = dict(coords=p, deltas=d, tolerance=tol, fonttools=bt,
                                         error=external_error(p, d, bt), optimum=opt)
    print('Python', sys.version.split()[0], '| fontTools', fontTools.__version__, '| seed 27914')
    print('Generated contours 160; external forward comparison on', points, 'points')
    print('External oracle all and constrained: 320 cases;', masks, 'candidate subsets')
    print('Coordinate shifts, cyclic shifts, reversal:', transforms, 'optimum count and multiplicity checks')
    print('Greedy missed minimum in', greedy_losses, 'cases; first witness:', json.dumps(greedy_example))
    print('fontTools optimizer differed in size or feasibility in', issues, 'cases; first witness:', json.dumps(fonttools_example))
    print('PASS: forward interpolation and exact optima agree with the independent exhaustive oracle.')


def sweep():
    s = json.loads(Path('examples/turnback.json').read_text())
    c = s['contours'][0]
    p, d = [tuple(v) for v in c['coords']], [tuple(v) for v in c['deltas']]
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('tolerance','full_count','minimum','all_minima','mandatory','greedy_size','fonttools_size','chosen_max_error'))
    for tol in range(16):
        opt = analyze(s, tol)['contours'][0]['optimal']
        ref, _ = subset_oracle(p, d, tol, list(range(len(p))))
        assert all(opt[k] == ref[k] for k in ref)
        baseline = iup_contour_optimize(d, p, tol)
        writer.writerow((tol, len(d), len(opt['anchors']), opt['solutions'], ' '.join(map(str,opt['mandatory'])),
                         len(greedy(p, d, tol)), sum(v is not None for v in baseline), external_error(p, d, opt['anchors'])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sweep', action='store_true')
    args = parser.parse_args()
    if args.sweep:
        sweep()
    else:
        verification()
