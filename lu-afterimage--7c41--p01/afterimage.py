"""A traceable mixed-precision iterative-refinement experiment."""
import argparse
import csv
import hashlib
import json
import platform
import tempfile
import warnings
from pathlib import Path

import mpmath as mp
import numpy as np
import scipy
from scipy.linalg import LinAlgWarning, lu_factor, lu_solve

TARGET = 1e-13
GAIN = 100


def case(n, condition, seed):
    rng = np.random.default_rng(seed)
    left = np.linalg.qr(rng.normal(size=(n, n)))[0]
    right = np.linalg.qr(rng.normal(size=(n, n)))[0]
    A = (left * np.geomspace(1, 1 / condition, n)) @ right.T
    return A, A @ rng.normal(size=n)


def validate(A, b):
    if A.ndim != 2 or A.shape[0] != A.shape[1] or not 1 <= len(A) <= 128:
        raise ValueError("A must be a square matrix of order 1–128")
    if b.shape != (len(A),):
        raise ValueError("b must be a vector matching A")
    if not (np.isfinite(A).all() and np.isfinite(b).all()):
        raise ValueError("A and b must be finite")


class Oracle:
    def __init__(self, A, b):
        self.A = mp.matrix(A.tolist())
        self.b = mp.matrix(b.tolist())
        self.abs_A = self.A.apply(abs)
        self.abs_b = self.b.apply(abs)
        self.scale_A = mp.mnorm(self.A, 'inf')
        self.scale_b = mp.norm(self.b, 'inf')
        self.solution = mp.lu_solve(self.A, self.b)

    def errors(self, x):
        vector = mp.matrix(x.tolist())
        denominator = self.scale_A * mp.norm(vector, 'inf') + self.scale_b
        row_residuals = self.b - self.A * vector
        residual = mp.norm(row_residuals, 'inf')
        row_scales = self.abs_A * vector.apply(abs) + self.abs_b
        omega = max((abs(r) / d if d else mp.mpf(0))
                    for r, d in zip(row_residuals, row_scales))
        eta = residual / denominator if denominator else mp.mpf(0)
        truth = mp.norm(self.solution, 'inf')
        error = mp.norm(vector - self.solution, 'inf')
        # Absolute error is reported separately for a zero solution.
        return float(eta), float(error / truth) if truth else None, float(error), float(omega)


def solve(A, b, steps=6):
    validate(A, b)
    rows = []
    digest = hashlib.sha256(A.astype('<f8').tobytes() + b.astype('<f8').tobytes()).hexdigest()
    info = dict(sha256=digest, status="budget_exhausted", meets_target=False,
                first_target_step=None, cycle_start=None, cycle_length=None)
    try:
        oracle = Oracle(A, b)
    except ZeroDivisionError:
        return {**info, 'status': 'oracle_singular_or_unresolved'}, rows

    def record(method, step, x):
        eta, forward, absolute, omega = oracle.errors(x)
        rows.append(dict(method=method, step=step, backward=eta,
                         relative_forward=forward, absolute_forward=absolute,
                         componentwise_backward=omega))

    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            x64 = np.linalg.solve(A, b)
            if np.isfinite(x64).all():
                record('FP64', 0, x64)
    except (np.linalg.LinAlgError, FloatingPointError):
        pass
    try:
        with warnings.catch_warnings(), np.errstate(over='raise', invalid='raise', divide='raise'):
            warnings.simplefilter('error', LinAlgWarning)
            factors = lu_factor(A.astype('f4'))
            if not np.isfinite(factors[0]).all():
                raise FloatingPointError
            x = lu_solve(factors, b.astype('f4')).astype('f8')
            if not np.isfinite(x).all():
                raise FloatingPointError
            record('mixed', 0, x)
            baseline = rows[-1]['backward']
            seen = {x.tobytes(): 0}
            for step in range(1, steps + 1):
                residual = b - A @ x
                dx = lu_solve(factors, residual.astype('f4'))
                updated = x + dx.astype('f8')
                if not np.isfinite(updated).all():
                    raise FloatingPointError
                record('mixed', step, updated)
                eta = rows[-1]['backward']
                if info['first_target_step'] is None and eta <= TARGET and baseline > 0 and eta <= baseline / GAIN:
                    info['first_target_step'] = step
                key = updated.tobytes()
                earlier = seen.get(key)
                if earlier is not None and info['cycle_start'] is None:
                    info['cycle_start'] = earlier
                    info['cycle_length'] = step - earlier
                    info['status'] = 'periodic_at_budget'
                seen[key] = step
                if np.array_equal(updated, x):
                    info['status'] = 'fixed_point'
                    break
                x = updated
            final = rows[-1]['backward']
            info['meets_target'] = bool(final <= TARGET and baseline > 0 and final <= baseline / GAIN)
    except LinAlgWarning:
        info['status'] = 'fp32_singular'
    except FloatingPointError:
        info['status'] = 'fp32_range_failure'
    return info, rows


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')


def experiment(out, sizes, conditions, seeds, steps):
    if out.exists():
        raise ValueError(f"output already exists: {out}")
    trials, trace, groups = [], [], []
    for n in sizes:
        for condition in conditions:
            group = []
            for seed in seeds:
                A, b = case(n, condition, seed)
                info, rows = solve(A, b, steps)
                key = dict(n=n, condition=condition, seed=seed)
                trials.append({**key, **info})
                trace.extend({**key, **r} for r in rows)
                group.append(info['meets_target'])
            groups.append(dict(n=n, condition=condition, successes=sum(group), total=len(group)))
    main = [r for r in trials if r['n'] in (16, 32) and r['condition'] in (100, 10000)]
    config = dict(sizes=sizes, conditions=conditions, seeds=seeds, steps=steps,
                  numpy=np.__version__, scipy=scipy.__version__, mpmath=mp.__version__,
                  python=platform.python_version(), precision_dps=mp.mp.dps,
                  predeclared=(sizes == [16, 32] and conditions == [1e2, 1e4, 1e6, 1e8, 1e10]
                               and seeds == list(range(12)) and steps == 6))
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        data = Path(tmp) / 'results'
        data.mkdir()
        write_csv(data / 'trials.csv', trials)
        if trace:
            write_csv(data / 'trace.csv', trace)
        dump(data / 'manifest.json', config)
        summary = dict(groups=groups, main_total=len(main),
                       main_successes=sum(r['meets_target'] for r in main))
        dump(data / 'summary.json', summary)
        data.rename(out)
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='command', required=True)
    run = sub.add_parser('experiment', help='generate matrices and save all trial rows')
    run.add_argument('out', type=Path)
    run.add_argument('--sizes', nargs='+', type=int, default=[16, 32])
    run.add_argument('--conditions', nargs='+', type=float, default=[1e2, 1e4, 1e6, 1e8, 1e10])
    run.add_argument('--seeds', nargs='+', type=int, default=list(range(12)))
    run.add_argument('--steps', type=int, default=6)
    one = sub.add_parser('solve', help='trace a supplied JSON system containing A and b')
    one.add_argument('system', type=Path)
    one.add_argument('--steps', type=int, default=6)
    args = ap.parse_args()
    try:
        if not 0 <= args.steps <= 100:
            raise ValueError('--steps must be 0–100')
        with mp.workdps(70):
            if args.command == 'solve':
                inp = json.loads(args.system.read_text())
                A, b = [np.asarray(inp[k], dtype='f8') for k in ('A', 'b')]
                info, trace = solve(A, b, args.steps)
                print(json.dumps(dict(info=info, trace=trace), indent=2, allow_nan=False))
            else:
                if any(n < 1 or n > 128 for n in args.sizes):
                    raise ValueError('sizes must be 1–128')
                if any(k < 1 or not np.isfinite(k) for k in args.conditions):
                    raise ValueError('conditions must be finite and >=1')
                if any(s < 0 for s in args.seeds):
                    raise ValueError('seeds must be nonnegative')
                for values in (args.sizes, args.conditions, args.seeds):
                    if len(values) != len(set(values)):
                        raise ValueError('duplicate settings would count the same case twice')
                print(json.dumps(experiment(args.out, args.sizes, args.conditions, args.seeds, args.steps), indent=2))
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as e:
        ap.exit(2, f'input/output error: {e}\n')


if __name__ == '__main__':
    main()
