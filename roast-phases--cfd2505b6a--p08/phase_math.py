"""Exact integration on the common subdivision of two piecewise-linear profiles."""
from bisect import bisect_left, bisect_right
from math import fsum
from profile_io import PHASES

def evaluate(profile, start, span, p, q, limit):
    a, b = start + p*span, start + q*span
    i = bisect_right(profile.clock, (a+b)/2)-1
    if i < 0 or i+1 >= len(profile.clock):
        return None, None, '采样范围外'
    t, u = profile.clock[i:i+2]
    v, w = profile.temp[i:i+2]
    if v is None or w is None:
        return None, None, '空读数'
    if u-t > limit:
        return None, None, '长间隔'
    def interp(x):
        return v + (w-v)*(x-t)/(u-t)
    return interp(a), interp(b), ''

def abs_mean(x,y):
    if (x < 0 < y) or (y < 0 < x):
        return (x*x+y*y)/(2*(abs(x)+abs(y)))
    return (abs(x)+abs(y))/2

def compare(a,b,limit):
    pieces, stats, gaps = [], [], []
    for index,phase in enumerate(PHASES):
        knots = {0.0,1.0}
        origins, spans = [], []
        for prof in (a,b):
            s,e = prof.anchors[index:index+2]
            origins.append(s)
            spans.append(e-s)
            lo,hi = bisect_right(prof.clock,s),bisect_left(prof.clock,e)
            knots.update((t-s)/(e-s) for t in prof.clock[lo:hi])
        knots = sorted(knots)
        valid,abs_areas,signed_areas = [],[],[]
        for p,q in zip(knots,knots[1:]):
            row = {'phase':phase,'p0':p,'p1':q}
            for label,prof,s,span in zip('AB',(a,b),origins,spans):
                v,w,cause = evaluate(prof,s,span,p,q,limit)
                row.update({label+'0_s':s+p*span,label+'1_s':s+q*span,
                            label+'0_C':v,label+'1_C':w,label+'_gap':cause})
            if row['A_gap'] or row['B_gap']:
                if (gaps and gaps[-1]['phase']==phase and gaps[-1]['p1']==p
                        and all(row[k]==gaps[-1][k] for k in ('A_gap','B_gap'))):
                    for k in ('p1','A1_s','B1_s'):
                        gaps[-1][k] = row[k]
                else:
                    gaps.append({k:row[k] for k in ('phase','p0','p1','A0_s','A1_s','B0_s','B1_s','A_gap','B_gap')})
                row.update(delta0_C=None,delta1_C=None)
            else:
                x,y = row['B0_C']-row['A0_C'],row['B1_C']-row['A1_C']
                row.update(delta0_C=x,delta1_C=y)
                valid.append(q-p)
                abs_areas.append((q-p)*abs_mean(x,y))
                signed_areas.append((q-p)*(x+y)/2)
            pieces.append(row)
        cover,area = fsum(valid),fsum(abs_areas)
        stats.append(dict(phase=phase,A_s=spans[0],B_s=spans[1],delta_s=spans[1]-spans[0],
                          common_fraction=cover,A_observed_s=cover*spans[0],B_observed_s=cover*spans[1],
                          mean_abs_C=area/cover if cover else None,
                          mean_B_minus_A_C=fsum(signed_areas)/cover if cover else None,
                          abs_area_A_Cs=area*spans[0] if cover else None,
                          abs_area_B_Cs=area*spans[1] if cover else None))
    return stats,pieces,gaps
