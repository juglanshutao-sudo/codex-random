"""Run the preregistered paired-catalog Monte Carlo and retain sufficient statistics."""
import argparse
import csv
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

from inference import estimates, interval, simulate

SEED = 4877202604
REPS = 2000
N = 400
FIELDS = ('scenario', 'width', 'cut', 'rep', 'n', 'steps', 'geometric', 'naive', 'half_bin', 'lr_low', 'lr_high')


def catalogs():
    for group, width in enumerate((0.1, 0.2, 0.5, 0.2)):
        rng = random.Random(SEED + group)
        for rep in range(1, REPS + 1):
            bins = simulate(rng, N, width)
            if group == 3:
                bins = [k for k in bins if k >= 2 or rng.random() < (0.20, 0.55)[k]]
            for cut in ((0, 1, 2) if group == 3 else (0,)):
                kept = [k - cut for k in bins if k >= cut]
                n, steps = len(kept), sum(kept)
                values = (*estimates(n, steps, width), *interval(n, steps, width)) if n else (None,) * 5
                yield ('thinned' if group == 3 else 'complete', width, cut, rep, n, steps, *values)


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row[:3]].append(row)
    result = []
    for (scenario, width, cut), all_rows in groups.items():
        retained = [r for r in all_rows if r[4] > 0]
        p = statistics.mean(r[9] <= 1 <= r[10] for r in retained)
        widths = [r[10] - r[9] for r in retained]
        entry = dict(scenario=scenario, width=width, cut=cut, replicates=len(all_rows),
                     empty=len(all_rows)-len(retained), mean_n=statistics.mean(r[4] for r in all_rows),
                     coverage=p, coverage_mcse=math.sqrt(p*(1-p)/len(retained)),
                     median_lr_width=statistics.median(widths))
        for i, name in enumerate(FIELDS[6:9], 6):
            values = [r[i] for r in retained if math.isfinite(r[i])]
            entry[name] = dict(finite=len(values), mean=statistics.mean(values),
                               median=statistics.median(values),
                               rmse=math.sqrt(statistics.mean((x-1)**2 for x in values)))
        result.append(entry)
    return result


def verdicts(summary):
    coarse = next(r for r in summary if r['scenario']=='complete' and r['width']==0.5)
    low, _, high = [r for r in summary if r['scenario']=='thinned']
    return {
        'coarse_naive_over_1.50': coarse['naive']['mean'] > 1.50,
        'coarse_half_under_0.95': coarse['half_bin']['mean'] < 0.95,
        'coarse_geometric_median_within_0.025': abs(coarse['geometric']['median']-1) < 0.025,
        'coarse_lr_coverage_in_band': 0.925 <= coarse['coverage'] <= 0.975,
        'thinned_low_cut_under_0.85': low['geometric']['median'] < 0.85,
        'thinned_high_cut_within_0.04': abs(high['geometric']['median']-1) < 0.04,
        'higher_cut_loses_events': high['mean_n'] < low['mean_n'],
        'higher_cut_widens_interval': high['median_lr_width'] > low['median_lr_width'],
    }


def run(dest):
    dest.mkdir(parents=True, exist_ok=True)
    rows = list(catalogs())
    with (dest/'catalog-statistics.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(FIELDS)
        writer.writerows(rows)
    summary = summarize(rows)
    out = dict(seed=SEED, generated_events=N, replicates=REPS, groups=summary, tests=verdicts(summary))
    (dest/'study.json').write_text(json.dumps(out, indent=2, allow_nan=False)+'\n')
    for group in summary:
        print(group['scenario'], group['width'], group['cut'], 'median b',
              round(group['geometric']['median'], 4), 'coverage', round(group['coverage'], 4))
    for name, passed in out['tests'].items():
        print('PASS' if passed else 'FAIL', name)
    return all(out['tests'].values())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('evidence'))
    raise SystemExit(0 if run(parser.parse_args().out) else 1)
