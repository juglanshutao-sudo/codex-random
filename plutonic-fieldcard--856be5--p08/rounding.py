"""Exact joint feasibility for rounded whole-rock volume percentages."""
from fractions import Fraction as R


def intervals(values, traces, step, limit):
    # (minimum, maximum, endpoints excluded). F=0 asserts identified absence
    # in the upper-triangle workflow. A reported trace is strictly positive.
    bounds = {k: (max(R(0), v-step/2), min(R(100), v+step/2), False)
              for k, v in values.items()}
    if values.get('F') == 0:
        bounds['F'] = (R(0), R(0), False)
    for k in traces:
        bounds[k] = (R(0), limit, True)
    low = sum(b[0] for b in bounds.values())
    high = sum(b[1] for b in bounds.values())
    if low > 100 or high < 100 or (traces and 100 in (low, high)):
        raise ValueError('modal composition cannot close to 100 at supplied resolution and trace limit')
    return bounds


def clip(polygon, constraint):
    """Clip convex vertices to a*x+b*y <= c, including point/line contacts."""
    a, b, c, _ = constraint
    result = []
    for previous, current in zip(polygon[-1:]+polygon[:-1], polygon):
        u = a*previous[0] + b*previous[1] - c
        v = a*current[0] + b*current[1] - c
        if (u < 0 < v) or (v < 0 < u):
            t = R(u, u-v)
            result.append(tuple(x+t*(y-x) for x,y in zip(previous, current)))
        if v <= 0:
            result.append(current)
    return result


def feasible(constraints):
    # Coordinates x=A+P, y=Q. Their physical range bounds the entire polygon.
    polygon = [(0,0), (100,0), (100,100), (0,100)]
    for constraint in constraints:
        polygon = clip(polygon, constraint)
        if not polygon:
            return False
    # If each strict cut has a witness, the mean of the vertices satisfies all.
    return all(any(a*x+b*y < c for x,y in polygon)
               for a,b,c,strict in constraints if strict)


def field_feasible(bounds, q_min, q_max, a_min, a_max):
    qlo, qhi, q_open = bounds['Q']
    mlo, mhi, m_open = bounds['M']
    alo, ahi, a_open = bounds['A']
    plo, phi, p_open = bounds['P']
    constraints = [(0,-1,-qlo,q_open), (0,1,qhi,q_open),
                   (-1,-1,mhi-100,m_open), (1,1,100-mlo,m_open),
                   (-1,-1,-10,True),  # M < 90 with exact closure and F=0
                   (q_min,q_min-100,0,False), (-q_max,100-q_max,0,False)]
    # With x=A+P, A lies above each lower line and below each upper line.
    # Compare every lower/upper pair to eliminate A without loosening closure.
    lower = [(0,alo,a_open), (1,-phi,p_open), (R(a_min,100),0,False)]
    upper = [(0,ahi,a_open), (1,-plo,p_open), (R(a_max,100),0,False)]
    for slope, intercept, strict in lower:
        for hi_slope, hi_intercept, hi_strict in upper:
            constraints.append((slope-hi_slope,0,hi_intercept-intercept,strict or hi_strict))
    return feasible(constraints)


def analyze(bounds, bands, cuts):
    fields = []
    # A nonzero/censored feldspathoid group cannot lie on the upper triangle.
    f_present = bounds['F'][1] > 0
    if not f_present:
        for low, high, ids in bands:
            ratios = cuts if len(ids) > 1 else (0,100)
            for left, right, field in zip(ratios, ratios[1:], ids):
                if field_feasible(bounds, low, high, left, right):
                    fields.append(field)
    # M>=90 can be feasible at an included endpoint. Try the intersection
    # with [90,100], then close it jointly with the other four components.
    mlo, mhi, m_open = bounds['M']
    others = [v for k,v in bounds.items() if k != 'M']
    low, high = max(mlo,90), mhi
    lower = low + sum(v[0] for v in others)
    upper = high + sum(v[1] for v in others)
    lower_open = (m_open and low == mlo) or any(v[2] for v in others)
    upper_open = m_open or any(v[2] for v in others)
    ultramafic = (low < high or (low == high and not m_open)) and (
        lower < 100 or (lower == 100 and not lower_open)) and (
        upper > 100 or (upper == 100 and not upper_open))
    outside = []
    if f_present:
        outside.append('F_present')
    if ultramafic:
        outside.append('M_ge_90')
    return {'component_intervals_percent': {
                k: {'low':str(lo),'high':str(hi),'open':op} for k,(lo,hi,op) in bounds.items()},
            'possible_fields': fields, 'crosses_boundary': len(fields)>1,
            'possible_out_of_scope': outside, 'crosses_scope_boundary': bool(fields and outside)}
