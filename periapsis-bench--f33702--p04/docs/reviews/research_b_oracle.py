"""Independent inverse-residual error bounds using Decimal and exact binary fractions."""
from collections import Counter
import csv
from decimal import Decimal as D, getcontext
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys

getcontext().prec = 125


def to_decimal(fraction):
    return D(fraction.numerator) / D(fraction.denominator)


def trig_remainder(x, first):
    """x−sin(x) (first=3) or 1−cos(x) (first=2); nonnegative on [0,pi]."""
    term = x ** first / math.factorial(first)
    value = term
    n = first
    while True:
        n += 2
        term *= -x * x / ((n-1)*n)
        new = value + term
        if new == value:
            return new
        value = new


def residual(e, mean, trial):
    # Exact binary subtraction protects the tiny cubic remainder from cancellation
    # when trial is precisely the solution of the linearized equation.
    return to_decimal((1-e)*trial-mean) + to_decimal(e)*trig_remainder(to_decimal(trial), 3)


def error_bounds(e, mean, trial):
    f = abs(residual(e, mean, trial))
    delta = to_decimal(1-e)
    bound = f / delta
    x = to_decimal(trial)
    left, right = max(D(0), x-bound), min(D('3.141592653589794'), x+bound)
    # On the positive half orbit, f' grows monotonically, so the derivative
    # throughout the interval between trial and root is in this range.
    lo = f/(delta + to_decimal(e)*trig_remainder(right, 2))
    hi = f/(delta + to_decimal(e)*trig_remainder(left, 2))
    return lo, hi, f


def main():
    folder = Path(sys.argv[1])
    results = Counter()
    problems = []
    with (folder/'bracket_stress.csv').open() as handle:
        for row in csv.DictReader(handle):
            e, mean, trial = map(F.from_float, (float.fromhex(row['e_hex']), float.fromhex(row['M_hex']), float(row['E'])))
            low, high, f = error_bounds(e, mean, trial)
            val = float(row['E_error'])
            if 'E_error_decimal' in row:
                decimal_error = D(row['E_error_decimal'])
                assert low*(1-D('1e-12')) <= decimal_error <= high*(1+D('1e-12')), (row, low, high)
            if not (float(low*(1-D('1e-12'))) <= val <= float(high*(1+D('1e-12')))):
                problems.append([row['k'], row['M'], row['method'], f"{low:.5E}",f"{high:.5E}",val])
            reported = D(row['ref_residual_decimal'])
            if reported != f:
                assert abs(reported - f) <= D('2e-16') * f, (row, f)
            results[row['method'],row['status']=='limit'] += 1
    sign = json.loads(Path(sys.argv[2]).read_text())
    e, mean, trial = (F.from_float(float.fromhex(sign[key])) for key in ('e_hex','M_hex','E_hex'))
    ref = residual(e, mean, trial)
    assert ref < 0 < sign['binary64_residual']
    print(f"signed_true={ref:.22E}; signed_binary64={sign['binary64_residual']:.16E}")
    print(f"stress_counts={dict(results)}; E_error_outside_inverse_bounds={len(problems)}")
    print("example_problems=", problems[:6])
    if problems:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
