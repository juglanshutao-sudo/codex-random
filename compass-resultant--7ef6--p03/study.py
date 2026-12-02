"""Paired fixed-composition trials for the registered compass study."""
import csv
import json
import random
import statistics
from pathlib import Path

from bearings import estimate

COHORTS = {'seam': 60, 'interior': 0, 'balanced': 30, 'imbalanced': 42}


def readings(seed, zeros, sigma):
    rng = random.Random(seed)
    return [((0 if i < zeros else 180) + rng.gauss(0, sigma)) % 360 for i in range(60)]


def median(values):
    defined = [v for v in values if v is not None]
    return statistics.median(defined) if defined else None


def summarize(records):
    gains = [r['arithmetic_error_deg'] - r['circular_error_deg'] for r in records
             if r['circular_error_deg'] is not None]
    reported = sum(r['decision'] == 'reported' for r in records)
    return {'trials': len(records), 'reported': reported, 'coverage': reported / len(records),
            'abstention': 1 - reported / len(records), 'median_R': median(r['R'] for r in records),
            'median_arithmetic_error_deg': median(r['arithmetic_error_deg'] for r in records),
            'median_circular_error_deg': median(r['circular_error_deg'] for r in records),
            'median_reported_error_deg': median(r['reported_error_deg'] for r in records),
            'median_paired_gain_deg': median(gains)}


def write_csv(path, records):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def trials(zeros, sigma):
    target = None if zeros == 30 else 0 if zeros > 30 else 180
    return [{'seed': seed, **estimate(readings(seed, zeros, sigma), 'deg', target=target)}
            for seed in range(100)]


def run(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    raw, summary = [], {}
    for cohort, zeros in COHORTS.items():
        group = trials(zeros, 5)
        raw.extend({'cohort': cohort, **row} for row in group)
        summary[cohort] = summarize(group)
    write_csv(output / 'trials.csv', raw)
    grid = []
    for sigma in (0, 5, 30, 60):
        for zeros in range(30, 61):
            grid.append({'sigma_deg': sigma, 'zero_count': zeros, **summarize(trials(zeros, sigma))})
    write_csv(output / 'grid.csv', grid)
    gates = {'seam_gain_gt_30': summary['seam']['median_paired_gain_deg'] > 30,
             'balanced_abstention_ge_95pct': summary['balanced']['abstention'] >= .95,
             'seam_coverage_ge_95pct': summary['seam']['coverage'] >= .95,
             'interior_coverage_ge_95pct': summary['interior']['coverage'] >= .95}
    result = {'protocol': 'P03-V0', 'cohorts': summary, 'gates': gates}
    (output / 'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return result
