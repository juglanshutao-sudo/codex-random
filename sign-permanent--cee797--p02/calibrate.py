#!/usr/bin/env python3
"""Calibrate observed errors against exact finite-budget signing laws."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal, MAX_EMAX, MIN_EMIN, localcontext
from fractions import Fraction
from math import gcd
from pathlib import Path


def tail_chance(law, budget, truth, tolerance, max_states):
    """Exact probability outside the inclusive tolerance band, or None over cap."""
    lo, hi = min(law), max(law)
    if lo == hi:
        return Fraction(int(abs(lo - truth) > tolerance * truth))
    step = gcd(*(k - lo for k in law))
    if 1 + budget * ((hi - lo) // step) > max_states:
        return None
    target = truth * budget
    limit = tolerance * target
    if len(law) == 2:
        # Count sequences with j high outcomes by an exact binomial recurrence.
        weight = law[lo] ** budget
        outside = 0
        for j in range(budget + 1):
            if abs(budget * lo + j * (hi - lo) - target) > limit:
                outside += weight
            if j < budget:
                weight = weight * (budget - j) * law[hi] // ((j + 1) * law[lo])
    else:
        # Coefficients of the B-fold product of the integer count polynomial.
        sums = {0: 1}
        for _ in range(budget):
            following = Counter()
            for total, weight in sums.items():
                for score, multiplicity in law.items():
                    following[total + score] += weight * multiplicity
            sums = following
        outside = sum(weight for x, weight in sums.items() if abs(x - target) > limit)
    return Fraction(outside, sum(law.values()) ** budget)


def dec(value):
    return Decimal(value.numerator) / Decimal(value.denominator)


def theory_fields(law, budget, truth, tolerance, repeats, empirical_mse, max_states):
    if not law:
        return {'tail_status': 'single_law_unavailable'}
    weight = sum(law.values())
    variance = Fraction(sum((x - truth) ** 2 * f for x, f in law.items()), weight)
    fourth = Fraction(sum((x - truth) ** 4 * f for x, f in law.items()), weight)
    mean_mse = variance / (budget * truth ** 2)
    var_mse = (fourth + (2 * budget - 3) * variance ** 2) / (repeats * budget ** 3 * truth ** 4)
    se = dec(var_mse).sqrt()
    chance = tail_chance(law, budget, truth, tolerance, max_states)
    return dict(theory_mse=dec(mean_mse), theory_mse_se=se,
                mse_z=dec(empirical_mse - mean_mse) / se if se else '',
                theory_tail=dec(chance) if chance is not None else '',
                tail_status='exact' if chance is not None else 'lattice_limit')


def calibrate(run, out, tolerance, max_states):
    manifest = json.loads((run / 'cases.json').read_text())
    repeats = manifest['repeats']
    samples = defaultdict(dict)
    with (run / 'repeats.csv').open() as f:
        for r in csv.DictReader(f):
            key = r['case'], int(r['budget'])
            index = int(r['repeat'])
            if index in samples[key]:
                raise ValueError(f'重复记录 {key} / {index}')
            samples[key][index] = int(r['score_sum'])
    rows = []
    for name, meta in manifest['cases'].items():
        truth = meta['truth']
        law = {int(s): w for s, w in (meta['gauge_distribution'] or {}).items()}
        if not law and meta['cycle_components'] is not None:
            c = meta['cycle_components']
            law = {0: 2 ** c - 1, 4 ** c: 1}
        for b in manifest['budgets']:
            group = samples.pop((name, b), {})
            if group.keys() != set(range(1, repeats + 1)):
                raise ValueError(f'重复号缺失或越界 {name} / {b}')
            row = dict(case=name, budget=b, truth=truth, repeats=repeats, tolerance=str(tolerance))
            if truth:
                target = truth * b
                errors = [total - target for total in group.values()]
                hits = sum(abs(x) > tolerance * target for x in errors)
                mse = Fraction(sum(x * x for x in errors), repeats * target ** 2)
                row.update(observed_mse=dec(mse), observed_tail_count=hits,
                           observed_tail=dec(Fraction(hits, repeats)))
                row.update(theory_fields(law, b, truth, tolerance, repeats, mse, max_states))
            else:
                row['tail_status'] = 'relative_undefined'
            rows.append(row)
    if samples:
        raise ValueError('分组数据含清单外的图或预算')
    fields = ('case budget truth repeats tolerance observed_mse theory_mse theory_mse_se mse_z '
              'observed_tail_count observed_tail theory_tail tail_status').split()
    with out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} 行有限预算校准：{out}')


def cli():
    reader = argparse.ArgumentParser(description='根据成组原始估计校准相对误差超限概率和 MSE 抽样波动')
    reader.add_argument('--run', required=True, type=Path, help='study.py 生成的实验目录')
    reader.add_argument('--tolerance', default='1/4', type=Fraction, help='相对误差绝对值容限')
    reader.add_argument('--max-states', default=4096, type=int, help='确切尾概率格点数上限')
    reader.add_argument('--out', type=Path, help='默认写入实验目录的 calibration.csv')
    args = reader.parse_args()
    if args.tolerance < 0 or args.max_states < 1:
        reader.error('容限须非负，格点数上限须为正')
    try:
        with localcontext() as ctx:
            ctx.prec = 24
            ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
            calibrate(args.run, args.out or args.run / 'calibration.csv', args.tolerance, args.max_states)
    except (ValueError, KeyError, OSError) as exc:
        reader.exit(2, f'校准输入或输出错误：{exc}\n')


if __name__ == '__main__':
    cli()
