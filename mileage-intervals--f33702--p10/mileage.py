#!/usr/bin/env python3
"""Train, inspect, and reuse a calibrated historical city-MPG predictor."""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from statistics import fmean

from model import FIELDS, TERMS, conformal_radius, fit, load_rows, parse_features, point, split

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'data' / 'auto-mpg.data'


def train(source, seed, coverage):
    parts = split(load_rows(source), seed)
    model = fit(parts['fit'])
    cal = sorted((abs(r['mpg'] - point(model, r)), r['id']) for r in parts['calibrate'])
    radius, rank = conformal_radius([score for score, _ in cal], coverage)
    model.update(radius=radius, coverage=coverage, rank=rank, calibration_n=len(cal))
    held = []
    for part in ('historical', 'future'):
        for r in sorted(parts[part], key=lambda r: r['id']):
            pred = point(model, r)
            held.append(dict(partition=part, id=r['id'], car_name=r['car_name'],
                             model_year=r['model_year'], observed_mpg=r['mpg'],
                             point_mpg=pred, lower_mpg=pred-radius, upper_mpg=pred+radius,
                             covered=abs(r['mpg'] - pred) <= radius))
    return dict(format='mileage-intervals/v1', source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                seed=seed, fit_ids=sorted(r['id'] for r in parts['fit']), model=model,
                calibration=[dict(id=i, abs_error=e) for e, i in cal], held_out=held)


def save(path, bundle):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False, encoding='utf-8') as handle:
        tmp = Path(handle.name)
        try:
            json.dump(bundle, handle, allow_nan=False, ensure_ascii=False, separators=(',', ':'))
            handle.write('\n')
            handle.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def read_bundle(path):
    bundle = json.loads(path.read_text())
    if not isinstance(bundle, dict) or bundle.get('format') != 'mileage-intervals/v1':
        raise ValueError('unsupported model bundle')
    model = bundle['model']
    if model['schema'] != 1 or model['terms'] != list(TERMS):
        raise ValueError('unsupported feature schema')
    for key in ('means', 'scales', 'beta'):
        if len(model[key]) != len(TERMS) or not all(math.isfinite(x) for x in model[key]):
            raise ValueError(f'invalid model {key}')
    if any(x <= 0 for x in model['scales']):
        raise ValueError('invalid model scales')
    for key in ('intercept', 'horsepower_median', 'median_mpg'):
        if not math.isfinite(model[key]):
            raise ValueError(f'invalid model {key}')
    scores = [r['abs_error'] for r in bundle['calibration']]
    if not scores or not all(math.isfinite(x) and x >= 0 for x in scores):
        raise ValueError('invalid calibration scores')
    radius, rank = conformal_radius(scores, model['coverage'])
    if (radius, rank, len(scores)) != (model['radius'], model['rank'], model['calibration_n']):
        raise ValueError('stored radius, rank or count disagrees with calibration evidence')
    return bundle


def predict(model, raw):
    row = parse_features(raw)
    warnings = []
    if row['horsepower'] is None:
        warnings.append(f"Missing horsepower: imputed fit median {model['horsepower_median']:g} hp.")
    for key in FIELDS:
        x = row[key]
        lo, hi = model['support'][key]
        if x is not None and not lo <= x <= hi:
            warnings.append(f'{key}={x:g} lies outside fit range [{lo:g}, {hi:g}].')
    # Extend the output contract only within one fit-range span past each end.
    far = []
    for key in FIELDS:
        x = row[key]
        lo, hi = model['support'][key]
        if x is not None and (x < lo - (hi-lo) or x > hi + (hi-lo)):
            far.append(key)
    result = dict(car_name=raw.get('car_name'), nominal_coverage=model['coverage'],
                  warnings=warnings, scope='Marginal coverage requires exchangeability with calibration cars.')
    if far:
        return dict(result, status='abstained', point_mpg=None, interval_mpg=None,
                    reason='More than one observed fit-range span outside support: ' + ', '.join(far))
    pred = point(model, row)
    return dict(result, status='estimated', point_mpg=pred,
                interval_mpg=[pred-model['radius'], pred+model['radius']])


def metrics(rows, median_mpg):
    n = len(rows)
    hits = sum(r['covered'] for r in rows)
    errors = [abs(r['observed_mpg'] - r['point_mpg']) for r in rows]
    return dict(n=n, hits=hits, coverage=hits/n, mae=fmean(errors),
                baseline=fmean(abs(r['observed_mpg']-median_mpg) for r in rows))


def report(bundle, by_year=False):
    m = bundle['model']
    print(f"Auto MPG · city-cycle MPG · seed {bundle['seed']}")
    print(f"Fit {len(bundle['fit_ids'])}   calibration {m['calibration_n']}   nominal {m['coverage']:.1%}"
          f"   rank {m['rank']}   half-width {m['radius']:.3f} MPG")
    print('sample           hits / n   coverage   MAE   median baseline')
    for partition in ('historical', 'future'):
        rows = [r for r in bundle['held_out'] if r['partition'] == partition]
        groups = [(partition, rows)]
        if by_year:
            groups += [(f'  {year}', [r for r in rows if r['model_year'] == year])
                       for year in sorted({r['model_year'] for r in rows})]
        for label, group in groups:
            s = metrics(group, m['median_mpg'])
            print(f"{label:14s}   {s['hits']:3d} / {s['n']:<3d}   {s['coverage']:6.1%}"
                  f"   {s['mae']:5.2f}   {s['baseline']:5.2f}")
    print('The historical test is from 1970–79. Future years 1980+ stress transfer; their coverage is empirical.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_subparsers(dest='command', required=True)
    training = action.add_parser('train', help='build a JSON model and its audit ledger')
    training.add_argument('--data', type=Path, default=SOURCE)
    training.add_argument('--out', required=True, type=Path)
    training.add_argument('--coverage', default=.9, type=float)
    training.add_argument('--seed', default=554, type=int)
    audit = action.add_parser('audit', help='inspect the unchanged held-out records')
    audit.add_argument('model', type=Path)
    audit.add_argument('--by-year', action='store_true')
    audit.add_argument('--rows', action='store_true', help='emit complete held-out CSV instead of summary')
    infer = action.add_parser('predict', help='load a saved model and a JSON car')
    infer.add_argument('model', type=Path)
    infer.add_argument('car', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'train':
            bundle = train(args.data, args.seed, args.coverage)
            save(args.out, bundle)
            report(bundle)
        elif args.command == 'audit':
            bundle = read_bundle(args.model)
            if args.rows:
                writer = csv.DictWriter(sys.stdout, list(bundle['held_out'][0]), lineterminator='\n')
                writer.writeheader()
                writer.writerows(bundle['held_out'])
            else:
                report(bundle, args.by_year)
        else:
            result = predict(read_bundle(args.model)['model'], json.loads(args.car.read_text()))
            print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError, IndexError, OverflowError) as exc:
        parser.exit(2, f'mileage: {exc}\n')


if __name__ == '__main__':
    main()
