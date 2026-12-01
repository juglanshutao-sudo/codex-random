"""Exact 5-limit arithmetic, bounded integer tuning search and experiment CLI."""
import argparse
import csv
import itertools
import json
from decimal import Decimal as D, ROUND_HALF_EVEN, getcontext
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

getcontext().prec = 48
HERE = Path(__file__).resolve().parent
MICRO = 1_000_000


@lru_cache(maxsize=2048)
def monzo(ratio):
    """Signed exponents of 2, 3 and 5 in a strictly positive rational."""
    f = Fraction(ratio)
    if f <= 0:
        raise ValueError("ratio must be positive")
    a, b = f.as_integer_ratio()
    result = []
    for p in (2, 3, 5):
        e = 0
        while a % p == 0:
            a //= p
            e += 1
        while b % p == 0:
            b //= p
            e -= 1
        result.append(e)
    if (a, b) != (1, 1):
        raise ValueError(f"{ratio} lies outside the 5-limit basis")
    return tuple(result)


@lru_cache(maxsize=2048)
def octaves(ratio):
    f = Fraction(ratio)
    return (D(f.numerator).ln() - D(f.denominator).ln()) / D(2).ln()


def nearest(x):
    return int(x.to_integral_value(rounding=ROUND_HALF_EVEN))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def read_palette(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        reader = csv.reader(f, strict=True)
        try:
            if next(reader, None) != ['ratio', 'weight']:
                raise ValueError("line 1: expected ratio,weight header")
            palette = []
            seen = set()
            for row in reader:
                try:
                    if len(row) != 2 or not all(field.strip() for field in row):
                        raise ValueError("expected two nonempty fields: ratio,weight")
                    r, w = Fraction(row[0]), int(row[1])
                    if w < 1 or r in seen:
                        raise ValueError("each ratio must be unique with positive integer weight")
                    monzo(r)
                except (ValueError, ZeroDivisionError) as exc:
                    raise ValueError(f"line {reader.line_num}: {exc}") from exc
                seen.add(r)
                palette.append((r, w))
        except csv.Error as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc
    if not palette:
        raise ValueError("empty palette")
    return palette


def metrics(n, palette, steps):
    errors = [nearest((D(step)/n-octaves(r))*1200*MICRO)
              for (r, _), step in zip(palette, steps, strict=True)]
    weights = [w for _, w in palette]
    return (max(w*abs(e) for w, e in zip(weights, errors)),
            sum(w*e*e for w, e in zip(weights, errors))), errors


def experiment(n, radius, comma, palette):
    if n < 1 or radius < 0 or radius > 64:
        raise ValueError("EDO must be positive and radius must be 0..64")
    basis = monzo(comma)
    prime = (n, nearest(n*octaves(3)), nearest(n*octaves(5)))
    rows = []

    def measure(method, steps, val, comma_image):
        score, errors = metrics(n, palette, steps)
        rows.append(dict(method=method, val=val, comma_steps=comma_image,
                         max_weighted_microcents=score[0], weighted_sse=score[1],
                         intervals=[dict(ratio=str(r), weight=w, steps=s, error_microcents=e)
                                    for (r,w),s,e in zip(palette,steps,errors)]))

    measure('interval_nearest', [nearest(n*octaves(r)) for r,_ in palette],
            None, nearest(n*octaves(comma)))
    exponents = [monzo(r) for r,_ in palette]
    measure('prime_nearest', [dot(prime,x) for x in exponents], prime, dot(prime,basis))
    candidates = []
    for a,b in itertools.product(range(prime[1]-radius,prime[1]+radius+1),
                                 range(prime[2]-radius,prime[2]+radius+1)):
        val = (n,a,b)
        if dot(val,basis) == 0:
            steps = [dot(val,x) for x in exponents]
            score,_ = metrics(n,palette,steps)
            candidates.append((score,val,steps))
    candidates.sort()
    if candidates:
        score,val,steps = candidates[0]
        measure('comma_constrained',steps,val,0)
    return dict(edo=n, comma=str(comma), radius=radius, box_size=(2*radius+1)**2,
                feasible=len(candidates), primary_ties=sum(
                    entry[0][0]==candidates[0][0][0] for entry in candidates),
                candidates=[dict(val=v,max_weighted_microcents=s[0],weighted_sse=s[1])
                            for s,v,_ in candidates], methods=rows)


def sweep(radius,comma,palette,start,stop):
    if start < 1 or stop < start:
        raise ValueError("require 1 <= start <= stop")
    runs=[experiment(n,radius,comma,palette) for n in range(start,stop+1)]
    rises=[]
    for a,b in zip(runs,runs[1:]):
        if a['feasible'] and b['feasible']:
            delta=b['methods'][-1]['max_weighted_microcents']-a['methods'][-1]['max_weighted_microcents']
            if delta>0:
                rises.append(dict(before=a['edo'],after=b['edo'],increase_microcents=delta))
    return dict(start=start,stop=stop,rises=rises,runs=runs)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='action',required=True)
    for cmd in ('inspect','sweep'):
        p=subs.add_parser(cmd)
        p.add_argument('--radius',type=int,default=2)
        p.add_argument('--comma',default='81/80')
        p.add_argument('--palette',type=Path,default=HERE/'intervals.csv')
        if cmd=='inspect':
            p.add_argument('edo',type=int)
        else:
            p.add_argument('--start',type=int,default=1)
            p.add_argument('--stop',type=int,default=72)
    args=parser.parse_args()
    try:
        palette=read_palette(args.palette)
        ratio=Fraction(args.comma)
        if args.action=='inspect':
            data=experiment(args.edo,args.radius,ratio,palette)
        else:
            data=sweep(args.radius,ratio,palette,args.start,args.stop)
    except (ValueError,OSError,ZeroDivisionError) as exc:
        parser.error(str(exc))
    print(json.dumps(data,indent=2 if args.action=='inspect' else None))


if __name__=='__main__':
    main()
