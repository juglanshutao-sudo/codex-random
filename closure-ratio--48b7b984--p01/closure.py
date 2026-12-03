"""Audit a named pair of components in positive compositions."""
import argparse
import csv
import json
import sys
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from pathlib import Path

D = Decimal


def positive(text, label):
    try:
        value = D(text)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{label}: expected positive decimal") from None
    if not value.is_finite() or value <= 0 or abs(value.adjusted()) > 5000:
        raise ValueError(f"{label}: expected positive finite decimal, exponent within +/-5000")
    if len(value.as_tuple().digits) > 40:
        raise ValueError(f"{label}: at most 40 significant digits supported")
    return value


def read_table(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if (len(header) < 3 or header[0] != 'sample' or not all(header)
                or len(set(header)) != len(header)):
            raise ValueError("header must begin with sample and contain distinct nonempty component names")
        names = header[1:]
        ids, rows, seen = [], [], set()
        for n, cells in enumerate(reader, 2):
            if len(cells) != len(header):
                raise ValueError(f"row {n}: wrong number of cells")
            sample, *values = cells
            if not sample or sample in seen:
                raise ValueError(f"row {n}: missing or repeated sample")
            seen.add(sample)
            ids.append(sample)
            rows.append(dict(zip(names, (positive(v, f'row {n} {c}') for c,v in zip(names,values)))))
    if len(rows) < 2:
        raise ValueError("at least two rows required")
    return names, ids, rows


def mean(values):
    return sum(values) / len(values)


def sample_variance(values):
    center = mean(values)
    return sum((v-center)**2 for v in values)/(len(values)-1)


def pearson(xs, ys, names, tolerance):
    xs, ys = list(map(Fraction, xs)), list(map(Fraction, ys))
    for values, label in zip((xs, ys), names):
        maximum = max(values)
        span = maximum - min(values)
        if span == 0:
            return dict(value=None, status=f'constant:{label}')
        if span / maximum <= tolerance:
            return dict(value=None, status=f'near_constant:{label}')
    xbar, ybar = mean(xs), mean(ys)
    dx = [x-xbar for x in xs]
    dy = [y-ybar for y in ys]
    gram = sum(x*y for x,y in zip(dx,dy))
    squared = gram**2 / (sum(x*x for x in dx)*sum(y*y for y in dy))
    magnitude = (D(squared.numerator)/D(squared.denominator)).sqrt()
    return dict(value=float(-magnitude if gram < 0 else magnitude), status='defined')


def exact_sum(values):
    # The least base-10 exponent fixes the integer unit of an exact sum.
    # Extra places allow a carry when several values share the leading exponent.
    places = max(v.adjusted() for v in values) - min(v.as_tuple().exponent for v in values)
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, places + len(str(len(values))) + 2)
        return sum(values)


def summarize(rows, ids, keep, pair, tolerance, proportional):
    records, ratios, xs, ys = [], [], [], []
    a,b = pair
    for sample, row in zip(ids, rows):
        total = exact_sum([row[k] for k in keep])
        percentages = {k:100*row[k]/total for k in keep}
        x,y = percentages[a],percentages[b]
        denominator = Fraction(total)
        xs.append(Fraction(row[a]) / denominator)
        ys.append(Fraction(row[b]) / denominator)
        if not proportional:
            ratios.append((x/y).ln())
        records.append(dict(sample=sample, denominator=str(total),
                            percent={k:format(v,'.16g') for k,v in percentages.items()}))
    return dict(keep=keep, pearson=pearson(xs,ys,pair,tolerance),
                vlr=0.0 if proportional else float(sample_variance(ratios)),rows=records)


def audit(path, pair, requested=None, scales=None, tolerance='1e-12'):
    names, ids, rows = read_table(path)
    if len(pair)!=2 or len(set(pair))!=2 or not set(pair)<=set(names):
        raise ValueError("pair must name two different input components")
    try:
        tol = D(tolerance)
    except InvalidOperation:
        raise ValueError("invalid tolerance") from None
    if not tol.is_finite() or not 0<=tol<1:
        raise ValueError("tolerance must be finite and in [0,1)")
    supplied = requested if requested is not None else [
        [c for c in names if c != drop] for drop in names if drop not in pair]
    views = [names]
    for keep in supplied:
        if len(set(keep))!=len(keep) or not set(pair)<=set(keep)<=set(names):
            raise ValueError("each keep set needs both target components and distinct known names")
        ordered = [c for c in names if c in keep]
        if ordered not in views:
            views.append(ordered)
    with localcontext() as ctx:
        # Allow cancellation between log ratios of adjacent 40-digit fractions.
        ctx.prec = 128
        factors = [positive(s,'scale') for s in scales] if scales is not None else [D(1)]*len(ids)
        if len(factors)!=len(ids):
            raise ValueError("one scale per row required")
        rows_scaled = [{k:v*f for k,v in row.items()} for row,f in zip(rows,factors)]
        a,b = pair
        ratio = Fraction(rows[0][a]) / Fraction(rows[0][b])
        proportional = all(Fraction(r[a]) == ratio * Fraction(r[b]) for r in rows)
        direct = D(0) if proportional else sample_variance([r[a].ln()-r[b].ln() for r in rows])
        result = dict(pair=list(pair), samples=ids, row_scales=list(map(str,factors)),
                      relative_span_tolerance=str(tol), log_base='e', ddof=1,
                      raw_pearson=pearson([r[a] for r in rows],[r[b] for r in rows], pair,tol),
                      scaled_raw_pearson=pearson([r[a] for r in rows_scaled],[r[b] for r in rows_scaled],pair,tol),
                      raw_log_difference_vlr=float(direct), views=[])
        for keep in views:
            view = summarize(rows,ids,keep,pair,tol,proportional)
            scaled = summarize(rows_scaled,ids,keep,pair,tol,proportional)
            view.update(scaled_pearson=scaled['pearson'], scaled_vlr=scaled['vlr'],
                        vlr_minus_raw=view['vlr']-float(direct))
            result['views'].append(view)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',type=Path)
    parser.add_argument('--pair',nargs=2,required=True,metavar=('A','B'))
    parser.add_argument('--keep',action='append',nargs='+',help='repeat for each view, always includes full table')
    parser.add_argument('--scales',nargs='+',help='positive factors in CSV row order')
    parser.add_argument('--tol',default='1e-12',help='Pearson relative span tolerance [0,1)')
    args=parser.parse_args()
    try:
        result = audit(args.csv,args.pair,args.keep,args.scales,args.tol)
    except (ValueError, OSError, csv.Error, UnicodeError) as exc:
        parser.exit(2,f'input error: {exc}\n')
    json.dump(result,sys.stdout,indent=2,ensure_ascii=False,allow_nan=False)
    print()


if __name__=='__main__':
    main()
