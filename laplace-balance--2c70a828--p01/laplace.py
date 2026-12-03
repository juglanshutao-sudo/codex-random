"""Gaver–Stehfest inversion and a paired arithmetic-precision experiment."""
import argparse
from decimal import Decimal as D, InvalidOperation, localcontext
from fractions import Fraction
from functools import cache
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile


FAMILIES = ('decay', 'double_pole', 'sine')
METHODS = ('double', 'fsum', 'decimal')
REFERENCE_DIGITS = 150


@cache
def weights(order):
    """Exact rational coefficients at the nodes k*log(2)/t, k=1,...,order."""
    if type(order) is not int or not 2 <= order <= 48 or order % 2:
        raise ValueError('order must be even and between 2 and 48')
    half = order // 2
    result = []
    for k in range(1, order + 1):
        magnitude = Fraction()
        for j in range((k + 1) // 2, min(k, half) + 1):
            numerator = j ** (half + 1) * math.comb(2 * j, j)
            denominator = math.factorial(half - j) * math.factorial(k - j) * math.factorial(2 * j - k)
            magnitude += Fraction(numerator, denominator)
        result.append((-1) ** (half + k) * magnitude)
    return tuple(result)


def transform(name, s):
    if name == 'decay':
        return 1 / (1 + s)
    if name == 'double_pole':
        return 1 / (1 + s) ** 2
    if name == 'sine':
        return 1 / (1 + s * s)
    raise ValueError(f'unknown family {name}')


def sine_series(t, digits):
    with localcontext() as ctx:
        ctx.prec = digits
        value = term = t
        k = 1
        while True:
            term = -term * t * t / ((2 * k) * (2 * k + 1))
            updated = value + term
            if updated == value:
                return updated
            value = updated
            k += 1


def analytic_reference(name, t):
    """For sin, refine after cancellation until two target-rounded results agree."""
    with localcontext() as ctx:
        target = ctx.prec
        if name != 'sine':
            with localcontext() as guard:
                guard.prec += 20
                estimate = (-t).exp() * (t if name == 'double_pole' else 1)
            return +estimate, target + 20
        working = target + 30
        previous = None
        while True:
            estimate = sine_series(t, working)
            rounded = +estimate
            if rounded and rounded == previous:
                return rounded, working
            # At t<=32 intermediate terms can dwarf a near-zero result.
            # Add digits lost to cancellation before comparing again.
            lost = max(0, -rounded.adjusted()) if rounded else working
            previous = rounded
            working = max(working + 32, target + lost + 40)


def analytic(name, t):
    return analytic_reference(name, t)[0]


def decimal_replay(name, t, coeffs, digits):
    with localcontext() as ctx:
        ctx.prec = digits
        step = D(2).ln() / t
        total = D(0)
        magnitude = D(0)
        for k, coefficient in enumerate(coeffs, start=1):
            w = D(coefficient.numerator) / coefficient.denominator
            term = w * transform(name, k * step)
            total += term
            magnitude += abs(term)
        return step * total, magnitude / abs(total) if total else None


def binary_replay(name, t, coeffs):
    step = math.log(2) / float(t)
    terms = [float(w) * transform(name, k * step) for k, w in enumerate(coeffs, start=1)]
    sequential = 0.0
    for term in terms:
        sequential += term
    return D.from_float(step * sequential), D.from_float(step * math.fsum(terms))


def point(name, time, order, digits):
    if name not in FAMILIES:
        raise ValueError(f'unknown family {name}')
    t = D(time)
    if not t.is_finite() or not D('0.001') <= t <= 32:
        raise ValueError('time must be finite and in [0.001, 32]')
    if not 16 <= digits <= 120:
        raise ValueError('decimal precision must be between 16 and 120')
    coeffs = weights(order)
    with localcontext() as ctx:
        ctx.prec = REFERENCE_DIGITS
        truth, reference_working = analytic_reference(name, t)
        baseline, cancellation = decimal_replay(name, t, coeffs, REFERENCE_DIGITS)
        sequential, accurate_sum = binary_replay(name, t, coeffs)
        trial, _ = decimal_replay(name, t, coeffs, digits)
        methods = {}
        for method, value in zip(METHODS, (sequential, accurate_sum, trial)):
            methods[method] = {
                'estimate': str(value),
                'abs_error': str(abs(value - truth)),
                'abs_distance_to_replay': str(abs(value - baseline)),
            }
        return {
            'family': name, 'time': str(t), 'order': order, 'decimal_digits': digits,
            'truth': str(truth), 'replay_150': str(baseline),
            'truth_accuracy': {'significant_digits': REFERENCE_DIGITS, 'working_digits': reference_working,
                               'basis': 'two_agreeing_rounded_evaluations' if name == 'sine' else 'guarded_decimal_exp'},
            'approximation_abs_error': str(abs(baseline - truth)),
            'sum_condition': str(cancellation) if cancellation is not None else None,
            'methods': methods,
        }


def exact_total(values):
    """Sum the exported nonnegative finite decimal observations without rounding."""
    with localcontext() as ctx:
        highest_digit = max(v.adjusted() for v in values)
        lowest_digit = min(v.as_tuple().exponent for v in values)
        ctx.prec = max(1, highest_digit - lowest_digit + len(str(len(values))) + 2)
        return str(sum(values, D(0)))


def summarize(rows, digits):
    tracks = {}
    for row in rows:
        tracks.setdefault((row['family'], row['time'], row['split']), []).append(row)
    trajectories = []
    rises = 0
    for (name, time, split), series in tracks.items():
        best = {}
        for method in METHODS:
            errors = [D(r['methods'][method]['abs_error']) for r in series]
            winner = min(range(len(errors)), key=errors.__getitem__)
            best[method] = {'best_order': series[winner]['order'], 'best_abs_error': str(errors[winner]),
                            'total_abs_error': exact_total(errors), 'points': len(errors),
                            'last_to_best': str(errors[-1] / errors[winner]) if errors[winner] else None}
            if method == 'double' and split == 'calibration' and any(b > a for a, b in zip(errors, errors[1:])):
                rises += 1
        trajectories.append({'family': name, 'time': time, 'split': split, 'best': best})
    holdout = []
    counts = {'better': 0, 'same': 0, 'worse': 0}
    for row in rows:
        methods = row['methods']
        error = D(methods['double']['abs_error'])
        improved = D(methods['fsum']['abs_error'])
        counts['better' if improved < error else 'worse' if improved > error else 'same'] += 1
        if row['split'] == 'holdout' and row['order'] == 40:
            item = methods['decimal']
            residual = D(item['abs_error'])
            distance = D(item['abs_distance_to_replay'])
            holdout.append({'time': row['time'], 'abs_error': str(residual),
                            'abs_distance_to_replay': str(distance),
                            'meets_both': residual > D('0.000001') and distance < D('1e-25')})
    worst = {}
    for method in METHODS:
        row = max(rows, key=lambda r: D(r['methods'][method]['abs_error']))
        worst[method] = {'family': row['family'], 'time': row['time'], 'order': row['order'],
                         'abs_error': row['methods'][method]['abs_error']}
    totals = {method: exact_total([D(row['methods'][method]['abs_error']) for row in rows])
              for method in METHODS}
    return {
        'points': len(rows), 'total_abs_error': totals,
        'h1': {'calibration_tracks_with_rise': rises, 'calibration_tracks': 12, 'supported': rises > 0},
        'h2': {'preregistered_precision': digits == 60,
               'supported': sum(case['meets_both'] for case in holdout) >= 2 if digits == 60 else None,
               'cases': holdout},
        'fsum_vs_double': counts, 'worst': worst, 'trajectories': trajectories,
    }


def survey(digits):
    cases = [(name, t, 'calibration') for name in FAMILIES for t in ('0.25', '1', '4', '8')]
    cases.extend(('sine', t, 'holdout') for t in ('5.5', '6.75', '7.5'))
    rows = []
    for name, t, split in cases:
        for order in range(6, 41, 2):
            rows.append(dict(point(name, t, order, digits), split=split))
    return {'schema': 2, 'decimal_digits': digits, 'summary': summarize(rows, digits), 'rows': rows}


def save_json(result, destination):
    path = Path(destination)
    with NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', delete=False) as out:
        temporary = Path(out.name)
    try:
        with temporary.open('w', encoding='utf-8') as out:
            json.dump(result, out, ensure_ascii=False, indent=1, allow_nan=False)
            out.write('\n')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    single = commands.add_parser('point', help='evaluate one time/order')
    single.add_argument('family', choices=FAMILIES)
    single.add_argument('time')
    single.add_argument('--order', type=int, default=16)
    study = commands.add_parser('survey', help='run the fixed calibration and holdout study')
    for command in (single, study):
        command.add_argument('--digits', type=int, default=60)
        command.add_argument('--out', type=Path, help='atomically write full JSON to an existing directory')
    args = parser.parse_args()
    try:
        result = (point(args.family, args.time, args.order, args.digits) if args.command == 'point'
                  else survey(args.digits))
        if args.out:
            save_json(result, args.out)
            if args.command == 'survey':
                summary = result['summary']
                print(f"{summary['points']} points | H1 {summary['h1']['supported']} | H2 {summary['h2']['supported']}")
            print(args.out)
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, InvalidOperation, OSError) as error:
        parser.exit(2, f'input/output error: {error}\n')


if __name__ == '__main__':
    main()
