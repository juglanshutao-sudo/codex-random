"""Independent checks for the revised P01–P04 research outputs. Python 3.10+ on Linux."""
from pathlib import Path
from collections import Counter
from itertools import combinations, product
from fractions import Fraction as F
from hashlib import sha256
from math import prod, fsum, ceil
from tempfile import TemporaryDirectory
import os, sys, subprocess, json, csv, signal
root = Path(__file__).resolve().parents[4]
paths = {i: next(root.glob(f'*--6e2fc8--p{i:02}')) for i in range(1, 5)}
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

def run(cmd, **kw):
    return subprocess.run([sys.executable, '-B', *cmd], cwd=path, capture_output=True, check=True, **kw)

def same(cmd, evidence):
    generated = run(cmd).stdout
    expected = (path / evidence).read_bytes()
    assert generated == expected, (cmd, evidence)
    print('match', evidence, sha256(generated).hexdigest())

def verify_shift():
    same(['ordered_lot.py'], 'results/v2-order.json')
    same(['shift_budget.py'], 'results/v3-shift.json')
    pools = [[{i for i in p} for p in combinations(range(6), d)] for d in (0, 2, 4)]

    def stop(bits, mode):
        for t in range(5):
            bad = sum((x < t for x in bits))
            if mode in ('both', 'reject-only') and bad >= 2:
                return t
            if mode in ('both', 'accept-only') and t - bad >= 3:
                return t
        return 4
    for mode in ('both', 'fixed', 'reject-only', 'accept-only'):
        counts = Counter((sum((stop(bits, mode) for bits in lots)) for lots in product(*pools)))
        for budget in range(13):
            d = json.loads(run(['shift_budget.py', '--lot', '6', '--sample', '4', '--accept', '1', '--defects', '0', '2', '4', '--budget', str(budget), '--mode', mode]).stdout)['shift']
            m = sum(counts.values())
            assert {int(t): F(p) for t, p in d['pmf'].items()} == {t: F(n, m) for t, n in counts.items()}
            assert F(d['p_exceeds_budget']) == F(sum((n for t, n in counts.items() if t > budget)), m)
            assert d['quantiles'] == {str(q): next((t for t in sorted(counts) if 100 * sum((n for k, n in counts.items() if k <= t)) >= q * m)) for q in [50, 90, 95, 99]}
        print(mode, dict(sorted(counts.items())))

def verify_stockout():
    sys.path.insert(0, str(path))
    from model import fit
    levels = [F(1, 5), F(2, 5), F(3, 5), F(4, 5)]
    cases = 0
    for rows in [((0, 0), (3, 3), (8, 9), (8, 9), (10, 11)), ((0, 0), (2, 3), (4, 5), (5, 5), (7, 7)), ((0, 1), (3, 3), (4, 4), (5, 5), (6, 7))]:
        for a in levels:
            rank = ceil(len(rows) * a) - 1
            poss = {sorted(x)[rank] for x in product(*([s] if s < c else range(s, 18) for s, c in rows))}
            b = fit(rows, a)['sample_quantile_bounds']
            assert poss == set(range(b['lower'], 1 + (17 if b['upper'] is None else b['upper'])))
            cases += 1
    print('independent finite completions, 5 days and four ranks', cases)
    same(['stockout.py', 'fit', 'fixtures/crossed-ambiguous.csv'], 'evidence/crossed-ambiguous.json')
    out = rt / 'snap'
    args = ['stockout.py', 'study', '--seeds', '1', '--train', '12', '--test', '12', '--regimes', 'mixed', '--out', str(out)]
    run(args)
    cur = out / '.stockout/current'
    start = cur.resolve()
    shim = 'import publication,stockout,os,signal,sys; publication.switch_current=lambda *args:os.kill(os.getpid(),signal.SIGKILL); stockout.main(sys.argv[1:])'
    proc = subprocess.run([sys.executable, '-B', '-c', shim, *args[1:], '--seed-start', '9'], cwd=path, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.returncode == -signal.SIGKILL and cur.resolve() == start
    old = {n: (out / n).read_bytes() for n in ('trials.csv', 'summary.csv')}
    assert old == {n: (start / n).read_bytes() for n in old}
    run(args + ['--seed-start', '9'])
    assert cur.resolve() != start and all(((start / n).read_bytes() == v for n, v in old.items()))
    for snap in (start, cur.resolve()):
        meta = json.loads((snap / 'run.json').read_bytes())
        assert {n: sha256((snap / n).read_bytes()).hexdigest() for n in old} == meta['sha256']
    print('child exit', proc.returncode, 'original', start.name, 'recovered', cur.resolve().name)

def verify_refinement():
    import math
    same(['review_cases.py'], 'evidence/review-cases.json')
    cfg = ['--functions', 'hidden_peak', '--layouts', 'uniform', '--nodes', '33', '--grid', '1001', '--seeds', '5']
    for subs in [1, 2, 4]:
        out = rt / f'grid-{subs}'
        run(['runge_scope.py', *cfg, '--edge-subdivisions', str(subs), '--out', str(out)])

        def rows(name):
            with (out / name).open() as f:
                return list(csv.DictReader(f))
        result = rows('refinement.csv')
        print('hidden_peak', subs, [(r['method'], r['base_edge_max'], r['used_edge_max'], r['used_x']) for r in result])
        assert all((abs(float(r['base_edge_max'])) < 1e-12 for r in result))
        if subs > 1:
            assert all((math.isclose(float(r['used_x']), 0.901, abs_tol=1e-15) and math.isclose(float(r['used_edge_max']), 1.0, abs_tol=1e-12) for r in result))
    sys.path.insert(0, str(path))
    from interpolation import make_basis, nodes
    xs = nodes('uniform', 49)
    ys = list(map(F.from_float, xs))
    q = -0.99
    t = F.from_float(q)
    d = 46
    den = F()
    coeff = [F() for _ in ys]
    for i in range(len(ys) - d):
        loc = ys[i:i + d + 1]
        den += F((-1) ** i, prod((t - v for v in loc)))
        for j, y in enumerate(loc):
            coeff[i + j] += F((-1) ** i, (t - y) * prod((y - v for v in loc if v != y)))
    exact = sum(map(abs, coeff)) / abs(den)
    for mode in ['binary64', 'auto']:
        v = fsum(map(abs, make_basis(xs, 'fh', d, precision=mode)(q)))
        err = float(abs(F.from_float(v) - exact) / exact)
        assert (err < 1e-14) == (mode == 'auto')
        print('FH46 norm', mode, v, 'rel_gap_fraction', err)

def verify_tie_paths():
    same(['sensitivity.py'], 'evidence/v2-slice.json')
    same(['tie_paths.py', 'verify'], 'evidence/v3-certificate.json')
    same(['tie_paths.py', 'atlas'], 'evidence/v3-tie-atlas.json')

    def allocations(p, h):
        n = sum(p)
        options = [range(h * pi // n, ceil(F(h * pi, n)) + 1) for pi in p]
        costs = {a: sum(((n * x - h * pi) ** 2 for x, pi in zip(a, p))) for a in product(*options) if sum(a) == h}
        return [a for a, v in costs.items() if v == min(costs.values())]

    def loss(x, y):
        return int(any((a > b for a, b in zip(x, y))))
    total = 0
    for p in [(1, 1, 1, 1), (1, 2, 3, 3), (1, 3, 4, 8), (6, 2, 2, 1), (3, 3, 4, 4)]:
        for first, last in [(1, 5), (3, 7)]:
            all_paths = list(product(*(allocations(p, h) for h in range(first, last + 2))))
            costs = [sum((loss(a, b) for a, b in zip(path, path[1:]))) for path in all_paths]
            r = json.loads(run(['tie_paths.py', 'show', *map(str, p), '--first', str(first), '--last', str(last)]).stdout)
            assert r['attainable'] == [min(costs), max(costs)]
            for v, w in zip(r['attainable'], r['witnesses']):
                assert tuple(map(tuple, w)) in all_paths and sum((loss(a, b) for a, b in zip(w, w[1:]))) == v
            total += len(costs)
    print('four-region full trajectories', total, 'comparisons', 10)
if __name__ == '__main__':
    cases = {1: verify_shift, 2: verify_stockout, 3: verify_refinement, 4: verify_tie_paths}
    slots = [int(s) for s in sys.argv[1:]] or list(cases)
    for slot in slots:
        path = paths[slot]
        print(f'P{slot:02} ({path.name})', flush=True)
        with TemporaryDirectory() as temporary_dir:
            rt = Path(temporary_dir)
            cases[slot]()
