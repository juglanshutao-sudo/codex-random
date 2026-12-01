"""Finite-sample randomized-response risk. All inputs and outputs are rational."""
import argparse
import csv
from fractions import Fraction as F
from itertools import product
from math import comb
import sys

ARMS = ('warner', 'low-yes', 'high-yes')
PREVALENCES = tuple(map(F, ('0', '1/20', '1/5', '1/2', '4/5', '19/20', '1')))
COMPLIANCE_ERRORS = (F(0), F(1, 10), F(1, 4))


def channel(r, arm):
    r = F(r)
    if r <= 1:
        raise ValueError("nominal privacy ratio must exceed 1")
    b, a = 1 / (r+1), r / (r+1)
    if arm == 'warner':
        return b, a
    if arm == 'low-yes':
        return b/2, a/2
    if arm == 'high-yes':
        return 1-a/2, 1-b/2
    raise ValueError(f"unknown arm {arm}")


def ratio(b, a):
    # When every participant says no, the two response distributions coincide.
    if b == a:
        return F(1)
    return max(a/b, (1-b)/(1-a))


def outcomes(n, p, c, b, a):
    q = (1-c) * (b + (a-b)*p)
    # Use a common integer denominator to avoid roundoff in binomial tails.
    num, den = q.numerator, q.denominator
    denom = den**n
    for y in range(n+1):
        mass = F(comb(n,y) * num**y * (den-num)**(n-y), denom)
        raw = (F(y,n)-b)/(a-b)
        yield y, mass, raw, max(F(0), min(F(1), raw))


def risk(r, n, p, c, arm):
    if type(n) is not int or n < 1:
        raise ValueError("sample size must be a positive integer")
    p, c = F(p), F(c)
    if not (0 <= p <= 1 and 0 <= c <= 1):
        raise ValueError("prevalence and always-no share must lie in [0,1]")
    b, a = channel(r, arm)
    d = a-b
    q = (1-c)*(b+d*p)
    raw_bias = (q-b)/d-p
    raw_mse = q*(1-q)/(n*d*d) + raw_bias**2
    total = clip_bias = clip_mse = below = above = F(0)
    for _, weight, raw, clipped in outcomes(n, p, c, b, a):
        total += weight
        clip_bias += weight*(clipped-p)
        clip_mse += weight*(clipped-p)**2
        if raw < 0:
            below += weight
        elif raw > 1:
            above += weight
    if total != 1:
        raise ArithmeticError("binomial mass does not sum to one")
    return dict(R=r,n=n,p=p,c=c,arm=arm,b=b,a=a,response_yes=q,
                effective_R=ratio((1-c)*b,(1-c)*a),raw_bias=raw_bias,raw_mse=raw_mse,
                clip_bias=clip_bias,clip_shift=clip_bias-raw_bias,clip_mse=clip_mse,
                prob_below=below,prob_above=above)


def grid():
    for r,n,p,c,arm in product((2,3,5),(1,4,16,64),PREVALENCES,COMPLIANCE_ERRORS,ARMS):
        yield risk(r,n,p,c,arm)


def write_rows(rows):
    first = next(rows)
    writer = csv.DictWriter(sys.stdout,fieldnames=first,lineterminator='\n')
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)


def rational(text):
    try:
        return F(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError(f"expected a finite rational number, got {text!r}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command',required=True)
    subs.add_parser('grid', help='write the registered grid as exact CSV to stdout')
    case = subs.add_parser('case', help='inspect one scenario')
    case.add_argument('--ratio', type=rational, default=F(3))
    case.add_argument('--n', type=int, default=4)
    case.add_argument('--p', type=rational, default=F(1,5))
    case.add_argument('--c', type=rational, default=F(0), help='independent always-no share')
    case.add_argument('--arm', choices=ARMS, default='warner')
    case.add_argument('--counts', action='store_true', help='output each possible count and its probability')
    args = parser.parse_args()
    if args.command == 'grid':
        write_rows(grid())
        return
    try:
        row = risk(args.ratio,args.n,args.p,args.c,args.arm)
    except ValueError as exc:
        parser.error(str(exc))
    if args.counts:
        rows = outcomes(args.n,args.p,args.c,row['b'],row['a'])
        write_rows(dict(y=y,probability=w,raw=raw,clipped=clipped) for y,w,raw,clipped in rows)
    else:
        write_rows(iter([row]))


if __name__ == '__main__':
    main()
