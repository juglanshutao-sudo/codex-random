"""Exact optimal rates for a nonnegative surcharge on one transportation cell."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from freight import northwest, parse_case, plans, price


def band_for(units, base, groups):
    """Intersect base + units*f <= other_base + other_units*f for all competitors."""
    lo, hi = Fraction(0), None
    for other_units, (other_base, _, _) in groups.items():
        diff = units - other_units
        if not diff:
            continue
        crossing = Fraction(other_base-base, diff)
        if diff < 0:
            lo = max(lo, crossing)
        else:
            hi = crossing if hi is None else min(hi, crossing)
    if hi is not None and hi < lo:
        return None
    return lo,hi


def envelope(costs, supply, demand, row, col):
    if not 0 <= row < len(supply) or not 0 <= col < len(demand):
        raise ValueError('cell index outside matrix; row and column start at zero')
    groups = {}
    for table in plans(supply,demand):
        units, base = table[row][col], price(costs,table)
        previous = groups.get(units)
        if previous is None or base < previous[0]:
            groups[units] = [base,1,table]
        elif base == previous[0]:
            previous[1] += 1
    bands = []
    for units,(base,count,table) in sorted(groups.items()):
        interval = band_for(units,base,groups)
        if interval is not None:
            lo,hi = interval
            bands.append(dict(units=units,base_cost=base,equal_plans=count,example=table,
                              start=lo,end=hi))
    nw = northwest(supply,demand)
    return dict(bands=bands,cell=[row,col],northwest_units=nw[row][col],
                northwest_base=price(costs,nw))


def at_fee(report, fee):
    if fee < 0:
        raise ValueError('surcharge must be nonnegative')
    active = [b for b in report['bands']
              if b['start'] <= fee and (b['end'] is None or fee <= b['end'])]
    value = active[0]['base_cost'] + active[0]['units']*fee
    nw = report['northwest_base'] + report['northwest_units']*fee
    return dict(fee=fee,optimum_cost=value,northwest_cost=nw,gap=nw-value,
                volumes=[b['units'] for b in active],equal_best_tables=sum(b['equal_plans'] for b in active))


def breakpoints(report):
    return sorted({v for b in report['bands'] for v in (b['start'],b['end'])
                   if v is not None})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('case',type=Path)
    p.add_argument('--cell',nargs=2,type=int,metavar=('ROW','COL'),required=True)
    p.add_argument('--at', metavar='FEE', help='optional nonnegative integer or rational surcharge')
    args = p.parse_args()
    try:
        costs,supply,demand = parse_case(json.loads(args.case.read_text()))
        report = envelope(costs,supply,demand,*args.cell)
        report['boundaries'] = [at_fee(report,x) for x in breakpoints(report)]
        if args.at is not None:
            report['query'] = at_fee(report,Fraction(args.at))
        print(json.dumps(report,default=str,indent=2))
    except (ValueError,ZeroDivisionError,OSError) as exc:
        p.exit(2,f'input error: {exc}\n')


if __name__ == '__main__':
    main()
