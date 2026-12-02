"""Window Gauge experimental protocol and deterministic CSV/JSON reports."""
import csv
import hashlib
import json
import math
import random
from collections import defaultdict, deque
from contextlib import ExitStack
from itertools import product
from statistics import fmean

from gauge import METHODS, PaneSampler, goal_rank, quantiles, rank_error

VERSION = 'window-gauge-v1'
ORDERED = ('sawtooth', 'switch37')
WORKLOADS = ORDERED + ('gaussian', 'tied')
WIDTHS = (193, 511, 1024, 2048, 353, 769)
PERCENTS = (50, 90, 99)
BUDGETS = (4, 8, 16)
TRACE_KEYS = ('workload', 'seed', 'budget', 'method', 'end', 'width', 'cutoff', 'boundary',
              'percent', 'exact', 'estimate', 'rank_error', 'active_slots', 'held_slots')
METRIC_KEYS = ('workload', 'seed', 'budget', 'method', 'percent', 'boundary', 'n',
               'error_sum', 'mean_rank_error', 'missing')
RESOURCE_KEYS = ('workload', 'seed', 'budget', 'method', 'peak_records', 'peak_blocks', 'capacity_bound')


def seed_for(*parts):
    label = '|'.join(map(str, (VERSION, *parts)))
    return int.from_bytes(hashlib.sha256(label.encode()).digest()[:8], 'big')


def generate(workload, seed, size=8192):
    rng = random.Random(seed_for('values', workload, seed))
    phase = random.Random(seed_for('shift-phase', seed)).randrange(74)
    for t in range(size):
        if workload == 'sawtooth':
            yield (t % 301) / 300 + rng.gauss(0, .03)
        elif workload == 'switch37':
            yield ((t + phase) // 37) % 2 + rng.gauss(0, .03)
        elif workload == 'gaussian':
            yield rng.gauss(0, 1)
        elif workload == 'tied':
            yield rng.randrange(8)
        else:
            raise ValueError('unknown workload')


def trace_writer(stream):
    writer = csv.DictWriter(stream, TRACE_KEYS, lineterminator='\n')
    writer.writeheader()
    return writer


def run_trial(data, name, seed, budget, writer=None, widths=WIDTHS, stride=31,
              pane=128, percents=PERCENTS):
    horizon = max(widths)
    sims = [PaneSampler(method, pane, budget, horizon, seed_for('sample', method, seed, budget))
            for method in METHODS]
    exact = deque(maxlen=horizon)
    totals = defaultdict(lambda: [0, 0., 0])
    queries = 0
    for end, value in enumerate(data, 1):
        exact.append(value)
        for s in sims:
            s.add(value)
        if end < horizon or (end-horizon) % stride:
            continue
        width = widths[queries % len(widths)]
        queries += 1
        cutoff = end - width
        boundary = 'aligned' if cutoff % pane == 0 else 'cut'
        ordered = sorted(list(exact)[-width:])
        for s in sims:
            active = s.active(width)
            estimates = quantiles(active, percents)
            for p, estimate in zip(percents, estimates):
                error = rank_error(ordered, estimate, p)
                cell = totals[s.method, p, boundary]
                cell[0] += 1
                cell[1] += error
                cell[2] += estimate is None
                if writer is not None:
                    row = (name, seed, budget, s.method, end, width, cutoff, boundary, p,
                           ordered[goal_rank(width, p)-1], estimate, error, len(active), s.held)
                    writer.writerow(dict(zip(TRACE_KEYS, row)))
    if not queries:
        raise ValueError(f'input must contain at least {horizon} observations for the largest width')
    metrics = [(name, seed, budget, *key, n, total, total/n, missing)
               for key, (n, total, missing) in sorted(totals.items())]
    # A suffix can intersect at most ceil((H-1)/pane)+1 complete or partial panes.
    bound = (math.ceil((horizon-1)/pane) + 1) * budget
    resources = [(name, seed, budget, s.method, s.peak, s.peak_blocks, bound) for s in sims]
    return metrics, resources


def paired_interval(pairs, draws=4000):
    def ratio(values):
        return sum(x for x, y in values) / sum(y for x, y in values)
    rng = random.Random(seed_for('bootstrap'))
    boots = sorted(ratio(rng.choices(pairs, k=len(pairs))) for _ in range(draws))

    def interpolate(p):
        idx = p * (draws - 1)
        lo = int(idx)
        return boots[lo] + (boots[min(lo + 1, draws - 1)] - boots[lo]) * (idx - lo)
    return ratio(pairs), interpolate(.025), interpolate(.975)


def summarize(rows, seeds, budgets):
    groups = defaultdict(lambda: [0., 0])
    primary = defaultdict(lambda: [0., 0])
    total_missing = 0
    for name, seed, budget, method, p, boundary, n, error_sum, _, missing in rows:
        total_missing += missing
        for key in ((name, budget, method, p), (name, budget, method, 'all')):
            cell = groups[key]
            cell[0] += error_sum
            cell[1] += n
        if budget == 8 and name in ORDERED:
            cell = primary[seed, method, name]
            cell[0] += error_sum
            cell[1] += n
    means = {f'{name}/{budget}/{method}/{p}': total/n
             for (name, budget, method, p), (total, n) in groups.items()}
    result = {'version': VERSION, 'seeds': seeds, 'budgets': budgets, 'widths': WIDTHS,
              'percentiles': PERCENTS, 'stream_length': 8192, 'stride': 31, 'missing': total_missing,
              'workload_means': means}
    if 8 in budgets:
        pairs = []
        for seed in seeds:
            pair = []
            for method in ('stratified', 'pooled'):
                means_by_workload = []
                for name in ORDERED:
                    total, n = primary[seed, method, name]
                    means_by_workload.append(total/n)
                pair.append(fmean(means_by_workload))
            pairs.append(pair)
        interval = None
        meets = None
        if len(pairs) >= 2:
            ratio, lo, hi = paired_interval(pairs)
            interval = [lo, hi]
            meets = ratio <= .85 and hi < 1.
        else:
            ratio = pairs[0][0] / pairs[0][1]
        result['primary'] = dict(stratified=fmean(x for x,y in pairs), pooled=fmean(y for x,y in pairs),
                                 ratio=ratio, reduction=1-ratio, interval_95=interval,
                                 bootstrap_seed=seed_for('bootstrap'), bootstrap_draws=4000 if interval else 0,
                                 meets_thresholds=meets,
                                 registered_sample=seeds == list(range(24)))
    return result


def write_rows(path, header, rows):
    with path.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def experiment(out, seeds, budgets, trace=False):
    out.mkdir(parents=True, exist_ok=True)
    rows, resources = [], []
    with ExitStack() as stack:
        writer = trace_writer(stack.enter_context((out/'trace.csv').open('w', newline=''))) if trace else None
        for name, seed in product(WORKLOADS, seeds):
            data = list(generate(name, seed))
            for budget in budgets:
                metrics, counts = run_trial(data, name, seed, budget, writer)
                rows.extend(metrics)
                resources.extend(counts)
    write_rows(out/'metrics.csv', METRIC_KEYS, rows)
    write_rows(out/'resources.csv', RESOURCE_KEYS, resources)
    report = summarize(rows, seeds, budgets)
    (out/'summary.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    return report


def parse_measurements(stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != ['value']:
        raise ValueError('input CSV must have one header named value')
    count = 0
    for row in reader:
        try:
            if None in row:
                raise ValueError
            value = float(row['value'])
            if not math.isfinite(value):
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError(f'invalid finite value at CSV line {reader.line_num}') from None
        count += 1
        yield value
    if count == 0:
        raise ValueError('input CSV is empty')


def replay(stream, out, seed, budget, widths, stride, pane, percents):
    return run_trial(parse_measurements(stream), 'replay', seed, budget, trace_writer(out),
                     widths, stride, pane, percents)
