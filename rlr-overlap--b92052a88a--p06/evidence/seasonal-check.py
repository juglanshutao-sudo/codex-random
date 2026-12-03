"""Re-run the independent counterexample and the actual pair through the public CLI."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--stage', choices=['v2', 'v3'], required=True)
stage = parser.parse_args().stage
for name, data_args in [
    ('hand', [ROOT / 'data/seasonal/A.rlrdata', ROOT / 'data/seasonal/B.rlrdata',
              '--start', '2000-01', '--end', '2001-12']),
    ('observed', ['--demo']),
]:
    for basis in ('all', 'longest'):
        args = [sys.executable, ROOT / 'overlap.py', *data_args, '--basis', basis]
        report = json.loads(subprocess.check_output(args))
        coverage = report['candidate_coverage'][basis]
        summary = dict(sample=name, basis=basis, observations=report['baseline_months'],
                       counts_jan_to_dec=list(coverage['sample_counts'].values()),
                       coverage=coverage['status'], missing=coverage['missing_calendar_months'],
                       observation_means_mm={s: v['baseline_mean_mm'] for s, v in report['stations'].items()})
        if stage == 'v3':
            balanced = json.loads(subprocess.check_output([*args, '--weighting', 'calendar-months']))
            summary.update(equal_month_status=balanced['status'],
                           equal_month_means_mm={s: v['baseline_mean_mm'] for s,v in balanced['stations'].items()},
                           equal_minus_observed_mm={
                               s:v['seasonal_comparison']['equal_minus_observation_mm']
                               for s,v in report['stations'].items()})
        print(json.dumps(summary, ensure_ascii=False))
