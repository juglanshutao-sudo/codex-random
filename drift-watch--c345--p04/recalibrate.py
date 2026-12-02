"""Sensitivity to smaller independent calibration blocks on the same holdout paths."""
import argparse
import csv
from pathlib import Path
from experiment import (METHODS, PRIMARY_SEED, PRIMARY, gate, records, summarize,
                        matched_budget, magnitude_verdict)

HERE = Path(__file__).resolve().parent


def examine():
    with (HERE / 'evidence/trials.csv').open() as stream:
        raw = list(csv.DictReader(stream))
    calibration = [row for row in raw if row['group'] == 'calibration']
    healthy = [row for row in raw if row['group'] == 'null']
    for block in range(6):
        sample = calibration[500*block:500*(block+1)]
        thresholds = [gate([float(r['max_'+m]) for r in sample]) for m in METHODS]
        false = [sum(float(r['max_'+m]) > t for r in healthy)
                 for m,t in zip(METHODS, thresholds)]
        paired = summarize(list(records(PRIMARY_SEED, PRIMARY, 1500, thresholds)), PRIMARY)['common']
        matched = matched_budget(*false, len(healthy))
        yield dict(block=block+1, calibration=len(sample), healthy=len(healthy),
                   ph_threshold=thresholds[0], window_threshold=thresholds[1],
                   ph_false=false[0], window_false=false[1], matched=matched,
                   common=paired['n'], effect=paired['window_minus_ph'],
                   lo=paired['ci95'][0], hi=paired['ci95'][1],
                   interpretation=magnitude_verdict(paired, matched))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    rows = list(examine())
    with parser.parse_args().out.open('w',newline='') as target:
        writer = csv.DictWriter(target,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
