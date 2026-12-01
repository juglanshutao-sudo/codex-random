"""Paired, chronological reconstruction experiment. Uses only the standard library."""
import argparse
import csv
import json
import math
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from ledger import HOUR, reconstruct, stamp

BASE = datetime(2024, 1, 1, tzinfo=timezone.utc)


def counter(values, start=BASE, offset=0):
    rows = [(start, offset)]
    for val in values:
        time, reading = rows[-1]
        rows.append((time + HOUR, reading + val))
    return rows


def sample(points, seed):
    rng = random.Random(seed)
    i = 0
    sparse = [points[i]]
    while i < len(points) - 1:
        i = min(i + rng.choice([1, 2, 4, 8, 16]), len(points) - 1)
        sparse.append(points[i])
    return sparse


def shape(h):
    return 9 + 33 * math.exp(-((h - 8) / 2.2)**2) + 58 * math.exp(-((h - 19) / 2.8)**2)


def synthetic(seed, regime):
    rng = random.Random(seed)
    history = [max(0, round(shape(i % 24) + rng.gauss(0, 3))) for i in range(24 * 14)]
    truth = []
    for i in range(24 * 7):
        hour = (i + (6 if regime == 'phase_shift' else 0)) % 24
        level = 30 if regime == 'flat' else shape(hour)
        truth.append(min(90, max(0, round(level + rng.gauss(0, 3)))))
    return counter(history), truth


def trial(history, truth, seed, cap):
    full = counter(truth, *history[-1])
    anchors = sample(full, seed)
    errors = {}
    for method in ['uniform', 'phase']:
        rows = list(reconstruct(anchors, history, method, cap))
        totals = Counter()
        hidden = []
        for row, actual in zip(rows, truth, strict=True):
            totals[row['anchor_end_utc']] += row['estimate_ticks']
            assert row['lower_ticks'] <= actual <= row['upper_ticks']
            assert row['lower_ticks'] <= row['estimate_ticks'] <= row['upper_ticks']
            if row['gap_hours'] > 1:
                hidden.append(abs(row['estimate_ticks'] - actual))
        worst = max(abs(totals[stamp(end)] - (b - a))
                    for (_, a), (end, b) in zip(anchors, anchors[1:]))
        assert worst == 0
        errors[method] = {'mae': round(mean(hidden), 5), 'largest_gap_residual': worst,
                          'hidden_hours': len(hidden), 'absolute_error_ticks': sum(hidden)}
    return errors


def report(trials):
    out = {'trials': trials}
    for method in ['uniform', 'phase']:
        denominator = sum(t[method]['hidden_hours'] for t in trials)
        out[method + '_pooled_mae'] = round(sum(t[method]['absolute_error_ticks'] for t in trials) / denominator, 5)
    out['phase_wins'] = sum(t['phase']['absolute_error_ticks'] < t['uniform']['absolute_error_ticks'] for t in trials)
    return out


def run():
    all_results = {}
    for regime in ['stable', 'phase_shift', 'flat']:
        trials = []
        for seed in range(12):
            history, truth = synthetic(seed, regime)
            trials.append({'seed': seed, **trial(history, truth, 1000 + seed, 90)})
        all_results[regime] = report(trials)
    return all_results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--example-dir', type=Path, help='also generate a deterministic calibration and anchor example')
    args = parser.parse_args()
    if args.example_dir:
        args.example_dir.mkdir(parents=True, exist_ok=True)
        hist, truth = synthetic(3, 'stable')
        for filename, readings in [('training.csv', hist), ('anchors.csv', sample(counter(truth[:24], *hist[-1]), 1003))]:
            with (args.example_dir / filename).open('w', newline='') as f:
                w = csv.writer(f, lineterminator='\n')
                w.writerow(['time', 'reading_ticks'])
                w.writerows((stamp(t), x) for t, x in readings)
    print(json.dumps(run(), indent=2))
