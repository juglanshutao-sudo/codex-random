"""Enumerate every unit daily pulse from a complete model year using overlap traces."""
from fractions import Fraction as F
import json

from calendar_axis import months, regular
from transfer import remap


def lookup(cal, year):
    return [(m,d,n) for m,n in enumerate(months(cal,year),1) for d in range(1,n+1)]


def study(source, target, year):
    src = regular(source,year,year,"daily")
    dst = regular(target,year,year,"daily")
    dates = lookup(source,year)
    target_dates = lookup(target,year)
    trace = {j: [] for j in range(len(dst))}
    remap(source,src,[1]*len(src),"sum",target,dst,trace=trace)
    parts = [[] for _ in src]
    for j, intersections in trace.items():
        for p in intersections:
            parts[p.source_index].append((target_dates[j],p.source_cell_fraction))
    spill = []
    edge_distance = []
    peaks = []
    for (month,day,month_length), outputs in zip(dates,parts):
        if sum(w for _,w in outputs) != 1:
            raise ValueError("unit pulse budget failed")
        outside_month = sum((w for (m,_,_),w in outputs if m!=month), F(0))
        spill.append(outside_month)
        if outside_month:
            edge_distance.append(min(day-1,month_length-day))
        peaks.append(max(w for _,w in outputs))
    worst = max(range(len(src)), key=lambda i:spill[i])
    return dict(source=source,target=target,year=year,unit_pulses=len(src),
                annual_residual_every_pulse="0",
                pulses_with_any_amount_outside_named_month=len(edge_distance),
                pulses_entirely_outside_named_month=spill.count(1),
                sum_outside_month_across_unit_pulses=str(sum(spill)),
                furthest_affected_source_day_from_nearest_month_edge=max(edge_distance,default=None),
                smallest_largest_daily_share=str(min(peaks)),
                first_worst_source_date=list(dates[worst][:2]),
                first_worst_outside_month_fraction=str(spill[worst]))


if __name__ == "__main__":
    print(json.dumps([study(s,t,y) for s,t,y in [
        ("noleap","noleap",2001),("360_day","proleptic_gregorian",2001),
        ("360_day","proleptic_gregorian",2000),("proleptic_gregorian","360_day",2000),
        ("noleap","proleptic_gregorian",2000)]],indent=2))
