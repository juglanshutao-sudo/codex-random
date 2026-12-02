"""Representation by sequence-length stress grid, distinct from the registered study."""
import argparse
import csv
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path

from forward import Model, METHODS, decimal_log, forward

LENGTHS = (1, 10, 300, 2048)
CASES = {'rare': (300, 308, 312, 316, 320, 323, 324),
         'common': (12, 16, 20, 40, 80, 160, 320)}


def analytic_log(weights, length):
    # Independent closed form for one state. Keep all digits through multiplication.
    with localcontext(prec=420):
        q = Decimal(weights[0]) / Decimal(sum(weights))
        return float(q.ln() * length)


def scores(value, reference):
    if not math.isfinite(value):
        return None, None, False
    error = abs(value - reference)
    # Rearrange the relative-error division to avoid subnormal tolerance rounding.
    within = error <= 2 * math.ulp(reference) or (
        (error - 2 * math.ulp(reference)) / abs(reference) <= 1e-11)
    return error, error / abs(reference), within


def run(out):
    rows = []
    for family, powers in CASES.items():
        for power in powers:
            base = 10**power
            weights = [3, base-3] if family == 'rare' else [base, 1]
            model = Model([1], [[1]], [weights])
            old_step = math.log(float(model.b[0][0]))
            for length in LENGTHS:
                seq = [0] * length
                reference = analytic_log(weights, length)
                old_log = 0.0
                for _ in seq:
                    old_log += old_step
                values = {'v1_log': old_log, 'decimal80': decimal_log(model, seq),
                          'decimal420': decimal_log(model, seq, 420)}
                values.update({m: forward(model, seq, m).logp for m in METHODS})
                for method, value in values.items():
                    error, relative, passed = scores(value, reference)
                    rows.append(dict(family=family, power=power, length=length, method=method,
                                     reference=reference, logp=value, absolute_error=error,
                                     relative_error=relative, passed=passed))
    with out.open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return {m: sum(r['passed'] for r in rows if r['method'] == m)
            for m in ('v1_log', 'decimal80', 'decimal420', *METHODS)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='destination CSV')
    print(json.dumps(run(parser.parse_args().out), indent=2))
