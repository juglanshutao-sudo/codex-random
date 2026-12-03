#!/usr/bin/env python3
"""Reproducible binary64 Bernstein evaluation experiment (standard library)."""
import argparse
import csv
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def parse_root(value):
    if not isinstance(value, str) or len(value) > 80:
        raise ValueError('root must be a rational string of at most 80 characters')
    a = F(value)
    if not F(1, 16) <= a <= F(15, 16) or a.denominator > 10**6:
        raise ValueError('root must be in [1/16, 15/16] with denominator <= 1000000')
    return a


def checked_int(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low}, {high}]')
    return value


def coefficients(a, n):
    return [(-a)**(n-i) * (1-a)**i for i in range(n+1)]


def casteljau(b, t):
    s = 1-t
    work = list(b)
    while len(work) > 1:
        work = [s*l + t*r for l,r in zip(work, work[1:])]
    return work[0]


def exact_targets(a, n, x):
    t = F(x)
    c = coefficients(a, n)
    weights = [math.comb(n,i)*t**i*(1-t)**(n-i) for i in range(n+1)]
    b = [float(v) for v in c]
    p = (t-a)**n
    q = sum(F(v)*w for v,w in zip(b,weights))
    cond_numerator = sum(abs(v)*w for v,w in zip(c,weights))
    return b, p, q, cond_numerator


def methods(b, t):
    n = len(b)-1
    # An explicit left-to-right accumulation; Python 3.12 sum uses compensation.
    y = 0.0
    for i,c in enumerate(b):
        y += c * math.comb(n,i) * (1-t)**(n-i) * t**i
    return {'direct':y, 'casteljau':casteljau(b,t)}


def sign(x):
    return (x > 0) - (x < 0)


def path_class(p,q,y):
    if sign(p)==sign(q)==sign(y):
        return 'all_agree'
    if sign(q)==sign(y):
        return 'storage_changed'
    if sign(p)==sign(q):
        return 'evaluation_changed'
    return 'restored' if sign(p)==sign(y) else 'both_changed'


def dec(value, digits=10):
    if value is None:
        return ''
    if not value:
        return '0'
    with localcontext() as ctx:
        ctx.prec = digits
        return format(Decimal(value.numerator)/Decimal(value.denominator), 'E')


def ratio(value, reference):
    return abs(value/reference) if reference else None


def exact_text(value):
    """Ordinary fractions stay decimal; very long ratios use integer hex literals."""
    if value is None:
        return None
    if max(value.numerator.bit_length(), value.denominator.bit_length()) <= 2000:
        return str(value)
    return f'{value.numerator:#x}/{value.denominator:#x}'


def parse_exact(text):
    """Read an exact JSON field, including any binary64 endpoint-scale fraction."""
    if text is None:
        return None
    if '0x' in text:
        numerator, denominator = text.split('/')
        return F(int(numerator, 16), int(denominator, 16))
    return F(text)


def point(a,n,x):
    b,p,q,kappa_numer = exact_targets(a,n,x)
    data = q-p
    for method,y in methods(b,x).items():
        yy = F(y)
        evaluate,total = yy-q,yy-p
        if total != evaluate+data:
            raise ArithmeticError('signed decomposition failed')
        yield method, dict(p=p,q=q,y=yy,storage=data,evaluation=evaluate,total=total,
                           storage_rel_p=ratio(data,p),evaluation_rel_q=ratio(evaluate,q),
                           evaluation_scaled_p=ratio(evaluate,p),total_rel_p=ratio(total,p),
                           kappa=ratio(kappa_numer,p),abs_storage=abs(data),
                           abs_evaluation=abs(evaluate),abs_total=abs(total))


def targets(a, exponents):
    root_x = float(a)
    for k in exponents:
        for direction in (-1,1):
            yield f'{direction:+d}@{k}', float(a+direction*F(1,2**k))
    yield 'nearest',root_x
    yield 'next_down',math.nextafter(root_x, -math.inf)
    yield 'next_up',math.nextafter(root_x, math.inf)


def decimal_check(b,x,q):
    # Independent control: decimal de Casteljau from exact binary64 inputs.
    # Absolute tolerance is referenced to the largest control coefficient.
    with localcontext() as context:
        context.prec=260
        bb=[Decimal.from_float(v) for v in b]
        approx=casteljau(bb, Decimal.from_float(x))
        diff=abs(F(approx)-q)
    scale=max(abs(F(v)) for v in b)
    if diff > scale*F(1,10**245):
        raise ArithmeticError('Decimal cross-check failed')
    return dec(diff)


def load_grid(path):
    config=json.loads(path.read_text())
    keys={'roots','degrees','exponents'}
    if not isinstance(config,dict) or set(config)!=keys:
        raise ValueError('grid needs exactly roots, degrees and exponents')
    for name in keys:
        if not isinstance(config[name],list) or not 1 <= len(config[name]) <= 32:
            raise ValueError(f'{name} must be a list of length 1..32')
    roots=[parse_root(v) for v in config['roots']]
    deg=[checked_int(v,1,20,'degree') for v in config['degrees']]
    exp=[checked_int(v,4,60,'exponent') for v in config['exponents']]
    if any(len(v)!=len(set(v)) for v in (roots,deg,exp)):
        raise ValueError('duplicate grid dimensions')
    if len(roots)*len(deg)*(2*len(exp)+3)>8000:
        raise ValueError('grid exceeds 8000 requested points')
    return roots,deg,exp


def write_figure(rows, out):
    """Show all sign paths for each root and requested t at one reported degree."""
    methods_order=('direct','casteljau')
    colors={'all_agree':'#d5dedc','storage_changed':'#9e2938','evaluation_changed':'#266baf',
            'restored':'#e99238','both_changed':'#673b80'}
    roots=list(dict.fromkeys(r['root'] for r in rows))
    offsets=list(dict.fromkeys(r['offset'] for r in rows))
    n=7 if any(r['degree']==7 for r in rows) else rows[0]['degree']
    cell=26
    width=max(810,182+cell*len(offsets))
    height=160+cell*2*len(roots)+104
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img"><title>Sign changes at degree {n}</title><desc>Both algorithms share the same binary64 inputs. Columns show signed offsets and adjacent machine inputs.</desc><rect width="100%" height="100%" fill="#fff"/>']
    def label(x,y,msg,size=13,extra=''):
        svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" fill="#152a2c" {extra}>{escape(str(msg))}</text>')
    label(18,33,f'Where does the sign change?   Degree {n}',22)
    label(18,57,'Rows share the same stored Bernstein coefficients. Columns use the actual binary64 input.',13)
    for j,off in enumerate(offsets):
        x=173+j*cell
        shown=off.replace('-1@','−').replace('+1@','+')
        label(x,128,shown,11,f'transform="rotate(-58 {x} 128)"')
    lookup={(r['root'],r['offset'],r['method']):r for r in rows if r['degree']==n}
    for i,a in enumerate(roots):
        for m,method in enumerate(methods_order):
            y=139+(2*i+m)*cell
            label(15,y+17,f'{a}   {method}')
            for j,off in enumerate(offsets):
                r=lookup[a,off,method]
                x=162+j*cell
                svg.append(f'<rect x="{x}" y="{y}" width="24" height="23" fill="{colors[r["sign_path"]]}"><title>{a}, {method}, {off}: {r["sign_path"]}, signs {r["sign_p"]}/{r["sign_q"]}/{r["sign_y"]}</title></rect>')
    y=159+2*len(roots)*cell
    for i,(name,color) in enumerate(colors.items()):
        x=16+(i%3)*240
        ly=y+(i//3)*24
        svg.append(f'<rect x="{x}" y="{ly}" width="15" height="15" fill="{color}"/>')
        label(x+21,ly+13,name.replace('_',' '))
    label(16,y+70,'±k = requested root ± 2^(−k). nearest, next_down, next_up are machine neighbors.',12)
    out.write_text('\n'.join(svg+['</svg>\n']))


def sweep(grid,out):
    roots,degrees,exponents=load_grid(grid)
    rows, checks, totals, pairs=[],[],Counter(),Counter()
    unique_inputs=set()
    for a in roots:
        for n in degrees:
            seen=set()
            for off,x in targets(a,exponents):
                key=(a,n,x)
                unique_inputs.add(key)
                dup=x in seen
                seen.add(x)
                scores={}
                for method,d in point(a,n,x):
                    p,q,y=d['p'],d['q'],d['y']
                    cat=path_class(p,q,y)
                    row=dict(root=str(a),degree=n,offset=off,t_hex=x.hex(),duplicate=int(dup),
                             method=method,sign_p=sign(p),sign_q=sign(q),sign_y=sign(y),sign_path=cat)
                    row.update({k:dec(v) for k,v in d.items()})
                    rows.append(row)
                    totals[method,cat]+=1
                    scores[method]=abs(d['evaluation'])
                left,right=scores['direct'],scores['casteljau']
                pairs['tie' if left==right else 'direct' if left<right else 'casteljau']+=1
                if n==degrees[len(degrees)//2] and off in ('nearest',f'+1@{exponents[0]}','next_up'):
                    b,p,q,_=exact_targets(a,n,x)
                    checks.append(dict(root=str(a),degree=n,offset=off,t_hex=x.hex(),abs_diff=decimal_check(b,x,q)))
    out.mkdir(parents=True,exist_ok=True)
    with (out/'points.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    categories = ('all_agree','storage_changed','evaluation_changed','restored','both_changed')
    strata = Counter((r['root'], r['degree'], r['method'], r['sign_path']) for r in rows)
    with (out/'strata.csv').open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('root','degree','method','requested_points',*categories))
        for a in roots:
            for n in degrees:
                for method in ('direct','casteljau'):
                    counts = [strata[str(a), n, method, cat] for cat in categories]
                    writer.writerow((str(a),n,method,sum(counts),*counts))
    summary=dict(points=len(rows)//2,unique_points=len(unique_inputs),rows=len(rows),
                 classes={m:dict(sorted((c,v) for (name,c),v in totals.items() if name==m))
                          for m in ('direct','casteljau')},
                 smaller_absolute_evaluation_error=dict(sorted(pairs.items())),
                 decimal_crosschecks=checks)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    write_figure(rows,out/'signs.svg')
    print(json.dumps({k:v for k,v in summary.items() if k!='decimal_crosschecks'},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest='mode',required=True)
    grid=modes.add_parser('sweep',help='run a paired grid and write CSV, JSON and SVG')
    grid.add_argument('--grid',type=Path,required=True)
    grid.add_argument('--out',type=Path,required=True)
    one=modes.add_parser('point',help='print exact rational targets and error components')
    one.add_argument('--root',required=True)
    one.add_argument('--degree',type=int,required=True)
    one.add_argument('--t-hex',required=True,help='exact binary64 input in hexadecimal')
    args=parser.parse_args()
    try:
        if args.mode=='sweep':
            sweep(args.grid,args.out)
        else:
            a=parse_root(args.root)
            n=checked_int(args.degree,1,20,'degree')
            x=float.fromhex(args.t_hex)
            if not math.isfinite(x) or not 0<=x<=1:
                raise ValueError('t must be finite in [0,1]')
            print(json.dumps({m:{k:exact_text(v) for k,v in d.items()}
                              for m,d in point(a,n,x)},indent=2))
    except (ValueError,ZeroDivisionError,OSError,OverflowError) as exc:
        parser.exit(2,f'input error: {exc}\n')


if __name__=='__main__':
    main()
