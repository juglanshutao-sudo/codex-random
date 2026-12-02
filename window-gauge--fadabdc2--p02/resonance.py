"""V3 follow-up: fixed vs freshly drawn sample offsets on held-out ramp periods."""
import argparse
from bisect import bisect_left
from collections import defaultdict
import csv
import gzip
import hashlib
import io
import json
from math import gcd
from pathlib import Path
from random import Random
from statistics import fmean, quantiles as cut_points

from gauge import goal_rank, rank_error
from study import write_rows

STRIDE = 16
PERIODS = (15, 16, 17, 30, 31, 32, 33, 34, 48, 64)
COARSE = (32, 48, 64)
COPRIME = (15, 17, 31, 33)
SEEDS = range(100, 108)
ENDS = (2048, 2303, 2816, 3331, 4096)
WIDTHS = (193, 769, 2048)
PERCENTILES = (50, 90, 99)
POLICIES = ('fixed', 'reset')
HEADER = ('seed', 'period', 'origin', 'initial_phase', 'policy', 'end', 'width',
          'percent', 'exact', 'estimate', 'active', 'distinct', 'rank_error')


def rng_for(*parts):
    name = '|'.join(str(s) for s in ('window-gauge-resonance-v3', *parts))
    return Random(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], 'big'))


def indices(initial_phase, shifts):
    return [STRIDE*b + (initial_phase + shift) % STRIDE for b, shift in enumerate(shifts)]


def window_sample(values, timestamps, end, width):
    left = bisect_left(timestamps, end-width)
    right = bisect_left(timestamps, end)
    return sorted(values[t] for t in timestamps[left:right])


def aggregate(by_cell, origins, schedules, out):
    cells = {key: total / count for key, (total, count) in by_cell.items()}
    by_period = []
    for p in PERIODS:
        for method in POLICIES:
            for q in PERCENTILES:
                values = [cells[s, p, method, q] for s in SEEDS]
                by_period.append((p, gcd(p, STRIDE), method, q, fmean(values), min(values), max(values)))
    write_rows(out/'periods.csv', ('period', 'gcd', 'policy', 'percent', 'mean_error',
                                  'min_seed_mean', 'max_seed_mean'), by_period)
    write_rows(out/'origins.csv', ('seed', 'period', 'origin'), origins)
    write_rows(out/'reset_schedule.csv', ('seed', 'block', 'shift'), schedules)

    def diff(seed, period):
        return fmean(cells[seed, period, 'fixed', q] - cells[seed, period, 'reset', q]
                     for q in PERCENTILES)

    contrasts = []
    for seed in SEEDS:
        coarse = fmean(diff(seed, p) for p in COARSE)
        coprime = fmean(diff(seed, p) for p in COPRIME)
        contrasts.append((seed, coarse, coprime, coarse-coprime, diff(seed, 16)))
    write_rows(out/'contrasts.csv', ('seed', 'multiple_gap', 'coprime_gap', 'contrast',
                                     'period16_gap'), contrasts)
    per_seed = [v[3] for v in contrasts]
    rng = rng_for('paired-bootstrap')
    boot = [fmean(rng.choices(per_seed, k=len(SEEDS))) for _ in range(4000)]
    # Inclusive quantiles interpolate at p * (n-1), matching the original study.
    bounds = cut_points(boot, n=400, method='inclusive')
    contrast = fmean(per_seed)
    lower, upper = bounds[9], bounds[389]
    gap16 = fmean(v[4] for v in contrasts)
    coprime = fmean(v[2] for v in contrasts)
    summary = dict(protocol='resonance-v3', input_length=4096, seeds=list(SEEDS),
                   distinct_initial_phases=16, periods=PERIODS, ends=ENDS, widths=WIDTHS,
                   query_rows=sum(n for total,n in by_cell.values()), positive_gap=gap16,
                   positive_error_criterion_met=gap16 >= .15, multiple_gap=fmean(v[1] for v in contrasts),
                   coprime_gap=coprime, negative_criterion_met=coprime < .02,
                   contrast=contrast, interval_95=[lower, upper], bootstrap_draws=4000,
                   heldout_criteria_met=contrast > .06 and lower > 0)
    (out/'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True)+'\n')
    return summary


def experiment(out):
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()):
        raise ValueError('choose a new or empty output directory')
    by_cell = defaultdict(lambda: [0., 0])
    origins, schedules = [], []
    with (out/'queries.csv.gz').open('wb') as raw:
        with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=6) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
                writer = csv.writer(stream, lineterminator='\n')
                writer.writerow(HEADER)
                for seed in SEEDS:
                    rng = rng_for('reset', seed)
                    shifts = [0] + [rng.randrange(STRIDE) for _ in range(255)]
                    schedules.extend((seed, b, shift) for b, shift in enumerate(shifts))
                    for p in PERIODS:
                        origin = rng_for('origin', seed, p).randrange(p)
                        origins.append((seed, p, origin))
                        data = [(t+origin) % p for t in range(4096)]
                        windows = [(end, width, sorted(data[end-width:end]))
                                   for end in ENDS for width in WIDTHS]
                        for f in range(STRIDE):
                            for method in POLICIES:
                                schedule = indices(f, shifts if method == 'reset' else [0]*256)
                                for end, width, ordered in windows:
                                    sample = window_sample(data, schedule, end, width)
                                    distinct = len(set(sample))
                                    if method == 'fixed' and width == 2048:
                                        assert distinct == p // gcd(p, STRIDE)
                                    for q in PERCENTILES:
                                        exact = ordered[goal_rank(width, q)-1]
                                        value = sample[goal_rank(len(sample), q)-1] if sample else None
                                        loss = rank_error(ordered, value, q)
                                        key = (seed, p, method, q)
                                        by_cell[key][0] += loss
                                        by_cell[key][1] += 1
                                        writer.writerow((seed, p, origin, f, method, end, width, q, exact,
                                                         value, len(sample), distinct, loss))
    return aggregate(by_cell, origins, schedules, out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(experiment(args.out), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'window-gauge: {exc}\n')
