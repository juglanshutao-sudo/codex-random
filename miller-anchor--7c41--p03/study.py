"""Generate the declared experiment or inspect every order in a single case."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import platform

import mpmath as mp
from miller import depth_report, downward, upward, validate


def reference(x, k):
    # mp.mpf(float) represents the supplied binary64 exactly at this precision.
    a = mp.mpf(x)
    return mp.sqrt(mp.pi / (2 * a)) * mp.besselj(k + mp.mpf('0.5'), a)


def number(v):
    return mp.nstr(v, 17) if v is not None else ''


def cases():
    for x in [1., 3., 8.]:
        for n in [20, 30]:
            yield 'primary', x, n, 30
    for center in [math.pi, 2 * math.pi, 4.493409457909064]:
        for x in [math.nextafter(center, 0), center, math.nextafter(center, math.inf)]:
            yield 'anchor-root', x, 25, 30
    for x, n in [(1e-8, 6), (1e-4, 6), (0.5, 16), (4., 60),
                 (20., 8), (20., 20), (75., 15), (75., 80), (8., 180)]:
        for margin in [0, 4, 16, 48, 96]:
            yield 'boundary', x, n, margin


def rows(group, x, n, margin, all_orders):
    validate(x, n, margin)
    reverse = downward(x, n, margin)
    sequences = {'ascending': upward(x, n), 'direct-seed': upward(x, n, True),
                 'miller-j0': reverse.j0, 'miller-j1': reverse.j1,
                 'miller-dual': reverse.dual}
    for k in range(n + 1) if all_orders else [n]:
        target = reference(x, k)
        for method, seq in sequences.items():
            val = seq[k]
            if val is None:
                state = 'zero-anchor'
            elif not math.isfinite(val):
                state = 'nonfinite'
            elif val == 0 and target != 0:
                state = 'rounded-zero'
            else:
                state = 'finite'
            err = abs(mp.mpf(val) - target) if val is not None and math.isfinite(val) else None
            is_reverse = method.startswith('miller-')
            yield dict(group=group, x=x, x_hex=x.hex(), order=n, k=k, margin=margin,
                       method=method, recurrence_steps=max(0, n - 1) if method in
                       ('ascending', 'direct-seed') else max(1, n + margin),
                       state=state, value=val, oracle=number(target),
                       abs_error=number(err), rel_error=number(err / abs(target)) if
                       err is not None and target else '', anchor_share_j0=(reverse.anchor_share_j0 if method == 'miller-dual' else None),
                       rescalings=reverse.rescalings if is_reverse else 0)


def write_csv(records, dest):
    import itertools
    it = iter(records)
    first = next(it)
    out = csv.DictWriter(dest, fieldnames=first, lineterminator='\n')
    out.writeheader()
    out.writerows(itertools.chain([first], it))


def experiment(out):
    out.mkdir(exist_ok=True, parents=True)
    raw = [row for case in cases() for row in rows(*case, all_orders=False)]
    with (out / 'trials.csv').open('w', newline='') as f:
        write_csv(raw, f)
    primary = [r for r in raw if r['group'] == 'primary']
    pairs = {}
    for r in primary:
        pairs.setdefault((r['x'], r['order']), {})[r['method']] = mp.mpf(r['rel_error'])
    passed = sum(v['miller-dual'] < mp.mpf('1e-11') and
                 v['miller-dual'] < v['ascending'] for v in pairs.values())
    info = {'support': 'supported within declared grid' if passed == len(pairs) else 'refuted',
            'primary_passed': passed, 'primary_cases': len(pairs), 'all_cases': len(raw)//5,
            'oracle_decimal_digits': mp.mp.dps, 'python': platform.python_version(),
            'mpmath': mp.__version__, 'csv_sha256': hashlib.sha256(
                (out / 'trials.csv').read_bytes()).hexdigest()}
    (out / 'summary.json').write_text(json.dumps(info, indent=2) + '\n')
    print(json.dumps(info, indent=2))


def main():
    import sys
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest='command', required=True)
    one = subs.add_parser('case', help='stream a CSV for all orders 0 through n')
    one.add_argument('x', type=float)
    one.add_argument('n', type=int)
    one.add_argument('--margin', type=int, default=30)
    run = subs.add_parser('run', help='regenerate all preregistered and boundary cases')
    run.add_argument('out', type=Path)
    depth = subs.add_parser('depth', help='compare successive Miller starting orders without an oracle')
    depth.add_argument('x', type=float)
    depth.add_argument('n', type=int)
    depth.add_argument('--max-margin', type=int, default=256)
    depth.add_argument('--rtol', type=float, default=1e-12)
    depth.add_argument('--atol', type=float, default=1e-16)
    args = p.parse_args()
    mp.mp.dps = 80
    try:
        if args.command == 'case':
            write_csv(rows('custom', args.x, args.n, args.margin, True), sys.stdout)
        elif args.command == 'depth':
            result = depth_report(args.x, args.n, args.max_margin, args.rtol, args.atol)
            print(json.dumps(result, indent=2, allow_nan=False))
        else:
            experiment(args.out)
    except ValueError as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
