"""Frozen simulation and paired whole-path inference; see PROTOCOL.md."""

import random
from statistics import fmean

from forecast import METHODS, score

REGIMES = {
    'thin': (.05, .05), 'sporadic': (.15, .15), 'frequent': (.30, .30),
    'surge': (.05, .30), 'retired': (.15, 0.)
}
STATIONARY = ('thin', 'sporadic', 'frequent')
METRICS = ('actual', 'bias', 'mae', 'week_cost_1', 'week_cost_4', 'week_cost_9')


def simulate(regime, seed):
    rng = random.Random(seed)
    before, after = REGIMES[regime]
    series = []
    for day in range(1400):
        event, size = rng.random(), rng.randint(1, 5)
        series.append(size if event < (before if day < 700 else after) else 0)
    return series


def normalized_gain(sample):
    c = sum(item[0] for item in sample)
    s = sum(item[1] for item in sample)
    actual = sum(item[2] for item in sample)
    return (abs(c) - abs(s)) / actual


def paired_interval(pairs):
    rng = random.Random(432603)
    n = len(pairs)
    estimates = sorted(normalized_gain([pairs[rng.randrange(n)] for _ in pairs])
                       for _ in range(1000))
    return estimates[24], estimates[974]


def run_experiment():
    seed_rows, summaries, hypotheses = [], [], []
    for regime in REGIMES:
        by_method = {name: [] for name in METHODS}
        pairs = []
        eligible = 0
        failures = 0
        for seed in range(128):
            series = simulate(regime, seed)
            rows = score(series, 700)
            for row in rows:
                seed_rows.append(dict(regime=regime, seed=seed, **row))
                by_method[row['method']].append(row)
            c, s, mean, zero = rows
            pairs.append((c['bias'], s['bias'], c['actual']))
            if regime == 'retired' and any(series[:700]):
                eligible += 1
                constant_positive = all(r['rate_min'] == r['rate_max'] > 0
                                        and r['week_cost_4'] > 0 for r in (c, s))
                failures += int(not constant_positive or zero['week_cost_4'] != 0)
        for method, group in by_method.items():
            entry = {k: fmean(r[k] for r in group) for k in METRICS}
            summaries.append(dict(regime=regime, method=method, paths=len(group), **entry))
        if regime in STATIONARY:
            effect = normalized_gain(pairs)
            lower, upper = paired_interval(pairs)
            hypotheses.append(dict(hypothesis='H1', regime=regime, effect=effect,
                                   lower=lower, upper=upper, passes=effect >= .015 and lower > 0))
        if regime == 'retired':
            hypotheses.append(dict(hypothesis='H2', regime=regime, eligible=eligible,
                                   failures=failures, passes=eligible > 0 and failures == 0))
    return seed_rows, summaries, hypotheses
