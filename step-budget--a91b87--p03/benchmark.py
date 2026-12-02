"""Replicate the fixed 18-cell comparison; writes raw trials before summaries."""
import argparse
import csv
import hashlib
import json
import platform
import random
import statistics
import time
from fractions import Fraction
from pathlib import Path

from step_budget import describe, solve

FAMILIES = ('broad_steps', 'ramp_appliance', 'paired_peaks')
LENGTHS = (48, 96)
BUDGETS = (2, 3, 6)
SEEDS = range(16)


def waveform(family, n, seed):
    rng = random.Random(seed)
    base = rng.randrange(220, 381)
    noise = [rng.randint(-8, 8) for _ in range(n)]
    if family == 'broad_steps':
        cuts = [n // 4, n // 2, 3 * n // 4]
        levels = [0, rng.randrange(100, 180), rng.randrange(10, 70), rng.randrange(160, 240)]
        shape = [levels[sum(i >= cut for cut in cuts)] for i in range(n)]
    elif family == 'ramp_appliance':
        rise = rng.randint(230, 310)
        start = rng.randrange(n // 4, 3 * n // 4)
        width = rng.randrange(2, n // 8 + 1)
        lift = rng.randint(15, 65)
        shape = [rise * i // (n - 1) + lift * (start <= i < start + width) for i in range(n)]
    elif family == 'paired_peaks':
        width = rng.randint(2, n // 10)
        first = rng.randint(n // 4, n // 2)
        second = first + width + rng.randint(2, n // 8)
        first_amp, second_amp = rng.randint(80, 170), rng.randint(80, 170)
        shape = [first_amp * (first <= i < first + width) +
                 second_amp * (second <= i < second + width) for i in range(n)]
    else:
        raise ValueError(f'unknown family: {family}')
    return [base + trend + err for trend, err in zip(shape, noise)]


def measure(values, k, seed, repeats):
    rows = {}
    times = {'exact': [], 'greedy': []}
    for trial in range(repeats):
        order = ('exact', 'greedy') if (trial + seed) % 2 == 0 else ('greedy', 'exact')
        for method in order:
            start = time.perf_counter_ns()
            fit = solve(values, k, method)
            times[method].append(time.perf_counter_ns() - start)
            rows[method] = fit
    exact, greedy = rows['exact'], rows['greedy']
    if exact.sse > greedy.sse or (k == 2 and exact.sse != greedy.sse):
        raise AssertionError('dominance or single-cut control violated')
    gain = (greedy.sse - exact.sse) / greedy.sse if greedy.sse else Fraction(0)
    row = {'relative_gain': float(gain)}
    for name, fit in rows.items():
        row.update({name + '_sse': str(fit.sse), name + '_ends': json.dumps(fit.ends),
                    name + '_candidates': fit.candidates, name + '_ns': json.dumps(times[name])})
    return row


def write_rows(path, rows):
    with path.open('w', newline='', encoding='utf8') as target:
        writer = csv.DictWriter(target, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def experiment(path, repeats=3):
    path.mkdir(parents=True, exist_ok=True)
    rows, groups = [], []
    for family in FAMILIES:
        for n in LENGTHS:
            for k in BUDGETS:
                cell = []
                for seed in SEEDS:
                    values = waveform(family, n, seed)
                    digest = hashlib.sha256(json.dumps(values).encode()).hexdigest()
                    row = dict(family=family, n=n, k=k, seed=seed, curve_sha256=digest)
                    row.update(measure(values, k, seed, repeats))
                    cell.append(row)
                rows.extend(cell)
                gains = [r['relative_gain'] for r in cell]
                group = dict(family=family, n=n, k=k, seeds=len(cell),
                             ties=gains.count(0), min_gain=min(gains),
                             median_gain=statistics.median(gains), max_gain=max(gains))
                for method in ('exact', 'greedy'):
                    group[method + '_median_candidates'] = statistics.median(r[method + '_candidates'] for r in cell)
                    group[method + '_median_ms'] = statistics.median(
                        statistics.median(json.loads(r[method + '_ns'])) / 1e6 for r in cell)
                groups.append(group)
    write_rows(path / 'raw.csv', rows)
    write_rows(path / 'cells.csv', groups)
    winner = max(rows, key=lambda r: r['relative_gain'])
    values = waveform(winner['family'], winner['n'], winner['seed'])
    detail = {key: winner[key] for key in ('family', 'n', 'k', 'seed', 'relative_gain')}
    detail.update(samples=values)
    for method in ('exact', 'greedy'):
        detail[method] = describe(values, solve(values, winner['k'], method))
    (path / 'largest-gap.json').write_text(json.dumps(detail, indent=2) + '\n', encoding='utf8')
    threshold_cells = [g for g in groups if g['k'] in (3, 6) and g['median_gain'] >= 0.10]
    result = dict(rows=len(rows), curves=len(set(r['curve_sha256'] for r in rows)), cells=len(groups),
                  threshold_cells=len(threshold_cells), tested_cells=12, repeats=repeats,
                  ties=sum(g['ties'] for g in groups), python=platform.python_version(),
                  platform=platform.system() + ' ' + platform.machine(),
                  outcome='supported within design' if threshold_cells else 'refuted within design')
    (path / 'outcome.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='directory for raw.csv, cells.csv and JSON results')
    parser.add_argument('--repeats', type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('repeats must be positive')
    print(json.dumps(experiment(args.directory, args.repeats), indent=2))
