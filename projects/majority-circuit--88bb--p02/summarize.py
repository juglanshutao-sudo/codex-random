"""Audit declared hypotheses, MC calibration, and the culture effect from the raw CSV."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path


def read_rows(path):
    with path.open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def summarize(folder):
    table = {(int(r['n']), r['culture']): r for r in read_rows(folder / 'census.csv')}
    p = {key: Fraction(row['cycle_probability']) for key, row in table.items()}
    odds = range(1,16,2)
    h1_failures = [n for n in odds if n >= 3 and p[n,'IC'] <= p[n,'IAC']]
    h2_failures = [{'n': n, 'culture': c} for n in range(3,16,2) for c in ('IC','IAC')
                   if p[n,c] <= p[n-2,c]]
    ratios = []
    for n in range(1,16):
        ic, iac = table[n,'IC'], table[n,'IAC']
        if int(iac['cycle']):
            cycle_weight = Fraction(int(ic['cycle']), int(iac['cycle']))
            population_weight = Fraction(int(ic['total']), int(iac['total']))
            ratio = cycle_weight / population_weight
            if ratio != p[n,'IC'] / p[n,'IAC']:
                raise ArithmeticError('Ratio certificate disagrees with reported probabilities')
            ratios.append({'n': n, 'labelled_arrangements_per_cyclic_histogram': str(cycle_weight),
                           'labelled_arrangements_per_histogram': str(population_weight),
                           'ic_over_iac': str(ratio)})
    calibration = []
    for row in read_rows(folder / 'simulation.csv'):
        exact = float(p[int(row['n']), row['culture']])
        calibration.append({'n': int(row['n']), 'culture': row['culture'], 'seed': int(row['seed']),
                            'error': float(row['probability']) - exact,
                            'covered': float(row['wilson_low']) <= exact <= float(row['wilson_high'])})
    return {'primary_odd_sizes': list(odds), 'H1_failed_sizes': h1_failures,
            'H2_failed_transitions_ending_at': h2_failures,
            'culture_weight_identity': ratios, 'simulation_comparison': calibration}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', nargs='?', type=Path, default=Path('evidence'))
    data = summarize(parser.parse_args().folder)
    print(json.dumps(data, indent=2))
