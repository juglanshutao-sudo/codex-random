"""Read physical displacement with a bounded linear print magnification per strip."""
from fractions import Fraction as F


GAUGE = F(50)


def clip(polygon, plane):
    """Intersect a closed polygon (also a segment or a point) with u*a + v*x + w <= 0."""
    if not polygon:
        return []
    u, v, w = plane
    kept = []
    start = polygon[-1]
    first = u*start[0] + v*start[1] + w
    for end in polygon:
        last = u*end[0] + v*end[1] + w
        if first * last < 0:
            t = first / (first-last)
            kept.append(tuple(s + t*(e-s) for s, e in zip(start, end)))
        if last <= 0:
            kept.append(end)
        start, first = end, last
    return list(dict.fromkeys(kept))


def measured_interval(kit, observations, tolerance, main_gauge, slider_gauge=None, gauge_error=F(0)):
    """Project feasible (main factor a, physical J0 displacement x, slider factor b) to x."""
    kit.check_tolerance(tolerance)
    if not observations:
        raise ValueError('at least one numbered J:M pair is required')
    if gauge_error < 0 or main_gauge <= gauge_error or (slider_gauge is not None and slider_gauge <= gauge_error):
        raise ValueError('each gauge length minus its nonnegative measurement error must be positive')
    low, high = (main_gauge-gauge_error)/GAUGE, (main_gauge+gauge_error)/GAUGE
    # The sloped top enforces travel on the actual printed fixed strip.
    polygon = list(dict.fromkeys([(low,F(0)), (high,F(0)), (high,kit.travel*high), (low,kit.travel*low)]))
    # Write every lower/upper bound on b as an affine function u*a + v*x + w.
    # On one sheet the magnification is shared; two sheets have separate gauge intervals.
    if slider_gauge is None:
        lower, upper = [(F(1),F(0),F(0))], [(F(1),F(0),F(0))]
    else:
        lower = [(F(0), F(0), (slider_gauge-gauge_error)/GAUGE)]
        upper = [(F(0), F(0), (slider_gauge+gauge_error)/GAUGE)]
    by_mark = {}
    for j, m in observations:
        if m is None or not 0 <= j <= kit.divisions or not kit.first <= m <= kit.last:
            raise ValueError(f'use printed J:M pairs with J in [0, {kit.divisions}] and M in [{kit.first}, {kit.last}]')
        by_mark.setdefault(j,set()).add(m)
    for j, mains in by_mark.items():
        offset = kit.slider_offset(j)
        # For one J, with a positive fixed scale, intermediate M constraints are redundant.
        for m in sorted({min(mains),max(mains)}):
            main = m * kit.pitch
            if offset == 0:
                polygon = clip(polygon, (-main, 1, -tolerance))
                polygon = clip(polygon, (main, -1, -tolerance))
            else:
                u, v, error = main/offset, -1/offset, tolerance/abs(offset)
                lower.append((u,v,-error))
                upper.append((u,v,error))
    # Eliminate b: at least one value satisfies all limits exactly when every lower <= every upper.
    for left in lower:
        for right in upper:
            polygon = clip(polygon, tuple(l-r for l,r in zip(left,right)))
            if not polygon:
                break
        if not polygon:
            break
    result = dict(model='separate scales' if slider_gauge is not None else 'shared scale',
                  gauge_nominal_mm=GAUGE, main_gauge_mm=main_gauge, slider_gauge_mm=slider_gauge,
                  gauge_error_mm=gauge_error, tolerance_mm=tolerance, marks=sorted(set(observations)),
                  interval_mm=[], endpoint_witnesses=[])
    if polygon:
        start = min(polygon, key=lambda p:(p[1],p[0]))
        end = max(polygon, key=lambda p:(p[1],p[0]))
        result['interval_mm'] = [start[1],end[1]]
        for a, x in dict.fromkeys([start,end]):
            b = max(u*a + v*x + w for u,v,w in lower)
            result['endpoint_witnesses'].append(dict(physical_mm=x, main_factor=a, slider_factor=b))
    return result
