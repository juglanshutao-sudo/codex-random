"""Measure how decimal working precision affects signs with coefficients held fixed."""
import argparse
from collections import Counter
import csv
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import json
from pathlib import Path

from ledger import casteljau, dec, exact_targets, load_grid, sign, targets


def study(grid, out, precisions):
    if not 1 <= len(precisions) <= 8 or any(not 2 <= p <= 512 for p in precisions):
        raise ValueError('choose 1..8 decimal precisions in [2,512]')
    if sorted(set(precisions)) != precisions:
        raise ValueError('precision levels must be increasing and distinct')
    roots, degrees, exponents = load_grid(grid)
    stats = {p: Counter() for p in precisions}
    out.mkdir(parents=True, exist_ok=True)
    with (out/'precision.csv').open('w', newline='') as stream:
        w = csv.writer(stream)
        w.writerow(['root','degree','offset','t_hex','digits','sign_p','sign_q','sign_y',
                    'y_decimal','abs_eval_error','abs_storage_error'])
        for root in roots:
            for n in degrees:
                for offset, x in targets(root, exponents):
                    b, p, q, _ = exact_targets(root,n,x)
                    x_dec = Decimal.from_float(x)
                    b_dec = [Decimal.from_float(v) for v in b]
                    last_error = None
                    for digits in precisions:
                        with localcontext() as ctx:
                            ctx.prec, ctx.rounding = digits, ROUND_HALF_EVEN
                            value = casteljau(b_dec, x_dec)
                        y = Fraction(value)
                        error = abs(y-q)
                        group = stats[digits]
                        group['points'] += 1
                        group['wrong_stored_sign'] += sign(y) != sign(q)
                        group['wrong_original_sign'] += sign(y) != sign(p)
                        group['storage_sign_changes'] += sign(q) != sign(p)
                        group['restored_original_despite_storage'] += sign(y)==sign(p)!=sign(q)
                        group['exact_stored_value'] += y == q
                        if last_error is not None:
                            group['error_worse_than_preceding_precision'] += error > last_error
                        last_error = error
                        w.writerow([root,n,offset,x.hex(),digits,sign(p),sign(q),sign(y),
                                    str(value),dec(error),dec(abs(q-p))])
    (out/'precision.json').write_text(json.dumps(stats, indent=2)+'\n')
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grid', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--digits', nargs='+', type=int, default=[16,34,68,136,272])
    args = parser.parse_args()
    try:
        print(json.dumps(study(args.grid, args.out, args.digits), indent=2))
    except (ValueError,ArithmeticError,OSError) as exc:
        parser.exit(2,f'input error: {exc}\n')


if __name__ == '__main__':
    main()
