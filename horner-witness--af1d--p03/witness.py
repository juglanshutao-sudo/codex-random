"""Reproducible cancellation experiment on a finite, normal-range binary64 grid."""
import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path


def horner(coefficients, x):
    result = coefficients[0]
    for coefficient in coefficients[1:]:
        result = result * x + coefficient
    return result


def two_sum(a, b):
    rounded = a + b
    recovered_b = rounded - a
    error = (a - (rounded - recovered_b)) + (b - recovered_b)
    return rounded, error


def split(a):
    expanded = (2**27 + 1) * a
    high = expanded - (expanded - a)
    return high, a - high


def two_product(a, b):
    rounded = a * b
    a_hi, a_lo = split(a)
    b_hi, b_lo = split(b)
    remainder = ((rounded - a_hi * b_hi) - a_lo * b_hi) - a_hi * b_lo
    return rounded, a_lo * b_lo - remainder


def compensated_horner(coefficients, x, trace):
    result = float(coefficients[0])
    correction = 0.0
    steps = []
    for coefficient in coefficients[1:]:
        product, product_error = two_product(result, x)
        result, sum_error = two_sum(product, float(coefficient))
        correction = correction * x + (product_error + sum_error)
        if trace:
            steps.append(dict(coefficient=coefficient, product=product,
                              product_error=product_error, rounded_sum=result,
                              sum_error=sum_error, correction=correction))
    return result, result + correction, steps


@dataclass(frozen=True)
class Case:
    key: str
    family: str
    multiplicity: int
    x: float

    @property
    def coefficients(self):
        n = self.multiplicity
        center = {'main': 1, 'root': 1, 'shifted': 2, 'positive': -1}[self.family]
        base = [math.comb(n, j) * (-center)**j for j in range(n + 1)]
        if self.family == 'shifted':
            return [a + 3 * b for a, b in zip(base + [0], [0] + base)]
        return base

    @property
    def degree(self):
        return self.multiplicity + int(self.family == 'shifted')

    def factored(self, x):
        if self.family == 'shifted':
            return (x - 2)**self.multiplicity * (x + 3)
        if self.family == 'positive':
            return (x + 1)**self.multiplicity
        return (x - 1)**self.multiplicity


def cases():
    for n in (4, 7, 10, 13):
        for family in ('main', 'shifted', 'positive'):
            center = 2 if family == 'shifted' else 1
            for sign, side in ((1, 'plus'), (-1, 'minus')):
                for m in (17, 23, 29, 31):
                    for k in range(8, 23):
                        yield Case(f'{family}-n{n}-{side}-m{m}-k{k}', family, n,
                                   center + sign * math.ldexp(m, -k))
        yield Case(f'root-n{n}', 'root', n, 1.0)


def qualifies(ordinary_error, comp_error, magnitude):
    return (ordinary_error > comp_error and ordinary_error >= 100 * comp_error
            and comp_error * 10**6 < magnitude)


def condition_band(kappa):
    if kappa is None:
        return 'undefined'
    if kappa < 10**8:
        return 'low'
    if kappa <= 10**24:
        return 'primary range'
    return 'severe'


def evaluate(case, trace=False):
    coefficients = case.coefficients
    x = Fraction.from_float(case.x)
    truth = case.factored(x)
    if horner(coefficients, x) != truth:
        raise ArithmeticError(f'factored and expanded exact oracles disagree on {case.key}')
    ordinary, compensated, steps = compensated_horner(coefficients, case.x, trace)
    if ordinary != horner(coefficients, case.x):
        raise ArithmeticError(f'ordinary binary64 recurrence diverged on {case.key}')
    with localcontext() as context:
        context.prec = 160
        decimal = horner([Decimal(a) for a in coefficients], Decimal.from_float(case.x))
    abs_plain = abs(Fraction(ordinary) - truth)
    abs_comp = abs(Fraction(compensated) - truth)
    magnitude = abs(truth)
    kappa = horner([abs(a) for a in coefficients], abs(x)) / magnitude if truth else None
    band = condition_band(kappa)
    expected_float = float(truth)
    decimal_float = float(decimal)
    mismatch = decimal_float != expected_float
    tied_neighbors = (mismatch and math.nextafter(decimal_float, expected_float) == expected_float
                      and (Fraction(expected_float) + Fraction(decimal_float)) / 2 == truth)
    return dict(case=case.key, family=case.family, multiplicity=case.multiplicity,
                degree=case.degree, x_hex=case.x.hex(), coefficients_desc=' '.join(map(str, coefficients)),
                truth=str(truth), kappa_exact=str(kappa) if truth else None,
                kappa=float(kappa) if truth else None, band=band,
                in_primary=case.family == 'main' and band == 'primary range',
                ordinary=ordinary, compensated=compensated, decimal160=str(decimal),
                correct_hex=expected_float.hex(), decimal_hex=decimal_float.hex(),
                decimal_matches=not mismatch, mismatch_at_midpoint=tied_neighbors,
                equal_errors=abs_plain == abs_comp, plain_abs_error=float(abs_plain),
                comp_abs_error=float(abs_comp), plain_rel_error=float(abs_plain/magnitude) if truth else None,
                comp_rel_error=float(abs_comp/magnitude) if truth else None,
                plain_sign_failure=sign(ordinary) != sign(truth),
                comp_sign_failure=sign(compensated) != sign(truth),
                ordinary_exact=abs_plain == 0,
                qualifies=qualifies(abs_plain, abs_comp, magnitude)), steps


def sign(a):
    return (a > 0) - (a < 0)


def counts(rows):
    return dict(rows=len(rows), qualifying=sum(r['qualifies'] for r in rows),
                ties=sum(r['equal_errors'] for r in rows),
                ordinary_exact=sum(r['ordinary_exact'] for r in rows),
                plain_sign_failures=sum(r['plain_sign_failure'] for r in rows),
                comp_sign_failures=sum(r['comp_sign_failure'] for r in rows),
                decimal_mismatches=sum(not r['decimal_matches'] for r in rows))


def summarize(rows):
    expected = {(c.key, c.family, c.degree, c.x.hex()) for c in cases()}
    observed = {(r['case'], r['family'], r['degree'], r['x_hex']) for r in rows}
    if len(rows) != len(expected) or observed != expected:
        raise ValueError('registered grid needs each main and control case exactly once')
    primary = [r for r in rows if r['in_primary']]
    totals = counts(primary)
    baseline = [r for r in rows if r['family'] == 'main']
    discrepancies = sum(not r['decimal_matches'] for r in baseline)
    supported = (len(primary) >= 30 and 5 * totals['qualifying'] >= 4 * len(primary)
                 and discrepancies == 0)
    groups = {}
    for r in rows:
        key = f"{r['family']} | {r['band']}"
        groups.setdefault(key, []).append(r)
    return dict(verdict='supported within declared grid' if supported else 'refuted on declared grid',
                primary=totals, main_rows=len(baseline), main_decimal_mismatches=discrepancies,
                primary_by_degree={n: counts([r for r in primary if r['degree'] == n])
                                   for n in (4, 7, 10, 13)},
                by_family_and_condition={key: counts(group) for key, group in sorted(groups.items())})


def report(summary):
    primary = summary['primary']
    lines = ['# Horner Witness results', '',
             f"**{summary['verdict'].capitalize()}.** "
             f"{primary['qualifying']} of {primary['rows']} primary rows met both accuracy targets "
             f"({primary['qualifying']/primary['rows']:.1%}, required 80%). "
             f"The 160-digit result differed from correctly rounded exact truth on "
             f"{summary['main_decimal_mismatches']} of {summary['main_rows']} main-grid rows.", '',
             'A qualifying row improves the absolute error by at least 100×, strictly improves on '
             'ordinary evaluation and keeps compensated relative error below one part per million. '
             'A sign failure includes returning zero for a nonzero answer.', '',
             '| Family and coefficient condition | Rows | Qualifying | Exact ordinary | Equal errors | Sign failures, ordinary | Sign failures, compensated | Decimal mismatches |',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for key, group in summary['by_family_and_condition'].items():
        label = key.replace(' | ', ', ')
        lines.append(f"| {label} | {group['rows']} | {group['qualifying']} | {group['ordinary_exact']} "
                     f"| {group['ties']} | {group['plain_sign_failures']} | "
                     f"{group['comp_sign_failures']} | {group['decimal_mismatches']} |")
    lines += ['', 'The primary condition interval includes both endpoints, 10⁸ and 10²⁴. '
              'Lower and higher finite values fall in the low and severe groups. '
              'Exact-root controls have undefined relative error and condition number.',
              '', '| Main degree in primary range | Qualifying / tested |', '|---:|---:|']
    for n, group in summary['primary_by_degree'].items():
        lines.append(f"| {n} | {group['qualifying']} / {group['rows']} |")
    return '\n'.join(lines) + '\n'


def write_sweep(path, rows):
    path.mkdir(parents=True, exist_ok=True)
    summary = summarize(rows)
    with (path / 'cases.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (path / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    (path / 'report.md').write_text(report(summary), encoding='utf-8')
    return summary


def precision_audit():
    """Post-hoc sensitivity of decimal evaluation; the locked test stays at 160."""
    main_cases = [case for case in cases() if case.family == 'main']
    result = []
    for precision in (80, 100, 160, 200, 250, 320, 400):
        failures = []
        with localcontext() as ctx:
            ctx.prec = precision
            for case in main_cases:
                exact = case.factored(Fraction.from_float(case.x))
                observed = horner([Decimal(a) for a in case.coefficients], Decimal.from_float(case.x))
                if float(observed) != float(exact):
                    failures.append(case.key)
        result.append(dict(digits=precision, tested=len(main_cases), mismatches=len(failures),
                           failed_cases=failures))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sweep = sub.add_parser('sweep', help='evaluate all cases and write the three evidence files')
    sweep.add_argument('--out', type=Path, required=True)
    trace = sub.add_parser('trace', help='emit one row and its per-step residuals as JSON')
    trace.add_argument('case', help='an ID from cases.csv, e.g. main-n10-plus-m23-k12')
    sub.add_parser('precision', help='print the post-hoc decimal precision sensitivity audit as JSON')
    args = parser.parse_args()
    if (sys.float_info.radix, sys.float_info.mant_dig, sys.float_info.rounds) != (2, 53, 1):
        parser.error('requires binary64 with round to nearest')
    if args.action == 'precision':
        print(json.dumps(precision_audit(), indent=2))
    elif args.action == 'trace':
        case = next((c for c in cases() if c.key == args.case), None)
        if case is None:
            parser.error('unknown case ID; use an ID from cases.csv')
        row, steps = evaluate(case, trace=True)
        print(json.dumps(dict(row=row, steps=steps), indent=2))
    else:
        rows = [evaluate(case)[0] for case in cases()]
        print(report(write_sweep(args.out, rows)))


if __name__ == '__main__':
    main()
