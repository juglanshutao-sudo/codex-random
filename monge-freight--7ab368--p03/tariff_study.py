"""Survey one-cell surcharge envelopes for all 3×3 positive margins of masses 3..6."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json

from experiment import BASE
from freight import bounded_rows, plans, price
from tariffs import at_fee, breakpoints, envelope


def study():
    totals, histogram = Counter(), Counter()
    examples = {}
    for mass in range(3,7):
        margins = [v for v in bounded_rows(mass,(mass,)*3) if min(v)>0]
        for a,b in product(margins,repeat=2):
            candidates = [(price(BASE,t),t) for t in plans(a,b)]
            for i,j in product(range(3),repeat=2):
                report = envelope(BASE,a,b,i,j)
                ends = breakpoints(report)
                probes = set(ends) | {(l+r)/2 for l,r in zip(ends,ends[1:])} | {ends[-1]+F(1,2)}
                totals['envelopes'] += 1
                histogram[len(ends)-1] += 1
                totals['positive_breakpoints'] += len(ends)-1
                totals['noninteger_positive_breakpoints'] += sum(t.denominator!=1 for t in ends[1:])
                for fee in sorted(probes):
                    got = at_fee(report,fee)
                    values = [base+t[i][j]*fee for base,t in candidates]
                    best = min(values)
                    optimal = [t for (_,t),value in zip(candidates,values) if value==best]
                    volumes = sorted({t[i][j] for t in optimal})
                    assert (best,len(optimal),volumes) == (got['optimum_cost'],got['equal_best_tables'],got['volumes'])
                    totals['checked_rates'] += 1
                    if len(volumes)>=3:
                        totals['three_or_more_volumes_at_a_rate'] += 1
                        examples.setdefault('multiway',dict(supply=a,demand=b,cell=[i,j],rate=str(fee),volumes=volumes,
                                                              optimum=str(best),equal_best_tables=len(optimal)))
                    if len(ends)>=3:
                        examples.setdefault('two_switches',dict(supply=a,demand=b,cell=[i,j],thresholds=list(map(str,ends[1:]))))
    return dict(totals=dict(totals),positive_breakpoint_histogram=dict(sorted(histogram.items())),examples=examples)


if __name__ == '__main__':
    print(json.dumps(study(),indent=2))
