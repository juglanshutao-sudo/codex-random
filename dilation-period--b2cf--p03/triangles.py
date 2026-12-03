"""Exact Ehrhart constituents for non-degenerate rational triangles."""
from fractions import Fraction as F
from math import lcm


def det(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def ceil_div(a, b):
    return -((-a)//b)


def family(d, control=False):
    if d < 2:
        raise ValueError("grid parameter must be at least 2")
    if control:
        return [(F(0), F(0)), (F(1), F(0)), (F(0), F(1, d))]
    return [(F(0), F(0)), (F(d), F(0)), (F(1), F(d-1, d))]


MOVES = [v+a+s for v in "ABC" for a in "xy" for s in "-+"]


def move(points, label, d):
    vertices = [list(pt) for pt in points]
    vertices["ABC".index(label[0])]["xy".index(label[1])] += F(1 if label[2]=="+" else -1, d)
    return [tuple(pt) for pt in vertices]


def row_count(vertices, d, t, strict=False):
    """CCW integer vertices represent original coordinates times d."""
    if t == 0:
        return 0 if strict else 1
    pts = [(t*x, t*y) for x,y in vertices]
    xmin = ceil_div(min(x for x,y in pts), d)
    xmax = max(x for x,y in pts)//d
    ymin = ceil_div(min(y for x,y in pts), d)
    ymax = max(y for x,y in pts)//d
    edges = list(zip(pts, pts[1:] + pts[:1]))
    total = 0
    for y in range(ymin, ymax+1):
        lo, hi = xmin, xmax
        for (ax,ay),(bx,by) in edges:
            dx, dy = bx-ax, by-ay
            # ccw determinant >= 0 (>= 1 on the integer numerator grid for interior).
            coef = -dy*d
            rhs = int(strict) - dx*(d*y-ay) - dy*ax
            if coef > 0:
                lo = max(lo, ceil_div(rhs, coef))
            elif coef < 0:
                hi = min(hi, rhs//coef)
            elif rhs > 0:
                hi = lo-1
                break
        total += max(0, hi-lo+1)
    return total


def box_count(vertices, d, t):
    """Oracle: partition the triangle into three subtriangles about each candidate."""
    pts = [(t*x,t*y) for x,y in vertices]
    full = abs(det(*pts))
    closed = interior = 0
    for y in range(ceil_div(min(y for x,y in pts),d), max(y for x,y in pts)//d+1):
        for x in range(ceil_div(min(x for x,y in pts),d), max(x for x,y in pts)//d+1):
            sub = [abs(det(pts[i],pts[(i+1)%3],(d*x,d*y))) for i in range(3)]
            if sum(sub) == full:
                closed += 1
                interior += all(sub)
    return closed, interior


def mismatch(values, p):
    return next(((r,(r+p)%len(values)) for r in range(len(values))
                 if values[r] != values[(r+p)%len(values)]), None)


def analyze(points, budget=2_000_000):
    if len(points) != 3 or any(len(pt) != 2 for pt in points):
        raise ValueError("expected three vertices of two coordinates each")
    d = lcm(*(z.denominator for point in points for z in point))
    vertices = [tuple(int(z*d) for z in pt) for pt in points]
    signed = det(*vertices)
    result = {"points":[[str(z) for z in pt] for pt in points], "denominator":d}
    if not signed:
        return dict(result, label="degenerate")
    # Bound the row sweeps at all dilations and the three rectangular oracle scans.
    # Translation does not affect these upper bounds.
    width = max(x for x, y in points) - min(x for x, y in points)
    height = max(y for x, y in points) - min(y for x, y in points)
    last = 5*d-1
    row_visits = 2*((last+1) + ceil_div(height.numerator*last*(last+1), 2*height.denominator))
    oracle_visits = sum((2 + int(t*width))*(2 + int(t*height)) for t in (1,2,3))
    estimate = row_visits + oracle_visits
    if estimate > budget:
        raise ValueError(f"denominator {d}: estimated {estimate} scan visits exceed budget {budget}; "
                         "use fractional coordinates or explicitly raise --budget")
    if signed < 0:
        vertices.reverse()
    area = F(abs(signed),2*d*d)
    counts = [row_count(vertices,d,t) for t in range(5*d)]
    # None at t=0 marks exclusion from reciprocity.
    interiors = [None] + [row_count(vertices,d,t,True) for t in range(1,5*d)]
    for t in range(1,4):
        if (counts[t], interiors[t]) != box_count(vertices,d,t):
            raise ArithmeticError(f"area-partition oracle disagrees at t={t} on {points}")

    polys = []
    for r in range(d):
        u,v,w = counts[r:r+2*d+1:d]
        a = F(w-2*v+u,2*d*d)
        b = F(v-u,d)-a*(2*r+d)
        c = u-a*r*r-b*r
        if a != area:
            raise ArithmeticError(f"leading term differs from area on {points}, r={r}")
        polys.append((a,b,c))
    for t in range(1,5*d):
        a,b,c = polys[t%d]
        if a*t*t+b*t+c != counts[t]:
            raise ArithmeticError(f"closed-count holdout differs on {points}, t={t}")
        a,b,c = polys[(-t)%d]
        if a*t*t-b*t+c != interiors[t]:
            raise ArithmeticError(f"reciprocity differs on {points}, t={t}")

    divisors = [n for n in range(1,d+1) if d%n == 0]
    excluded = []
    for p in divisors:
        match = mismatch(polys,p)
        if match is None:
            break
        r,s = match
        i = next(i for i in range(3) if polys[r][i]!=polys[s][i])
        excluded.append({"candidate":p,"r":r,"s":s,"power":2-i,
                         "at_r":str(polys[r][i]),"at_s":str(polys[s][i])})
    periods = [next(n for n in divisors if mismatch([q[i] for q in polys], n) is None)
               for i in range(3)]
    if lcm(*periods)!=p:
        raise ArithmeticError("coefficient periods disagree with joint period")
    if d == 1:
        label = "integral"
    elif p == 1:
        label = "collapse"
    elif p < d:
        label = "partial"
    else:
        label = "full"
    return dict(result, label=label, period=p, area=str(area), coef_periods=periods,
                polynomials=[[str(z) for z in q] for q in polys], excluded=excluded,
                closed=counts, interior=interiors)
