"""Incircle classifiers for planar points with finite binary64 coordinates."""
import math
import sys
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, permutations

U = 2.0**-53
ORIENT_BOUND = (3.0 + 16.0*U)*U
INCIRCLE_BOUND = (10.0 + 96.0*U)*U
BINARY64 = (sys.float_info.radix, sys.float_info.mant_dig, sys.float_info.rounds) == (2, 53, 1)
MIN_SAFE, MAX_SAFE = 2.0**-100, 2.0**100


def sign(x):
    return (x > 0) - (x < 0)


@dataclass(frozen=True)
class Decision:
    orientation: int | None
    incircle: int | None

    @property
    def label(self):
        if self.orientation is None:
            return "unavailable"
        if self.orientation == 0:
            return "degenerate"
        if self.incircle is None:
            return "unavailable"
        return {-1: "outside", 0: "on", 1: "inside"}[self.orientation * self.incircle]


def orientation_terms(points):
    (ax, ay), (bx, by), (cx, cy) = points[:3]
    return (ax-cx)*(by-cy), (ay-cy)*(bx-cx)


def cross_lift_terms(points):
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = points
    ax, ay = ax-dx, ay-dy
    bx, by = bx-dx, by-dy
    cx, cy = cx-dx, cy-dy
    return ((ax*ax + ay*ay, bx*cy, by*cx),
            (bx*bx + by*by, cx*ay, cy*ax),
            (cx*cx + cy*cy, ax*by, ay*bx))


def translated_det(terms):
    (a,p,q), (b,r,s), (c,t,u) = terms
    return a*(p-q) + b*(r-s) + c*(t-u)


def baseline(points):
    left, right = orientation_terms(points)
    orient = left-right
    if not math.isfinite(orient):
        return Decision(None, None)
    if orient == 0:
        return Decision(0, None)
    det = translated_det(cross_lift_terms(points))
    return Decision(sign(orient), sign(det) if math.isfinite(det) else None)


def integers(points):
    """Scale all input coordinates by one positive power of two, exactly."""
    ratios = [[v.as_integer_ratio() for v in row] for row in points]
    scale = max(d for row in ratios for _, d in row)
    return [[n*(scale//d) for n, d in row] for row in ratios]


def exact(points):
    coords = integers(points)
    left, right = orientation_terms(coords)
    orient = sign(left - right)
    return Decision(orient, sign(translated_det(cross_lift_terms(coords))) if orient else None)


def certificate(det, bound):
    return dict(estimate=det, absolute_error_bound=bound,
                absolute_ratio=abs(det)/bound if bound else None,
                strictly_certified=abs(det) > bound)


def filtered(points, trace=None):
    """Return (decision, stages requiring exact arithmetic)."""
    if not BINARY64 or any(v and not MIN_SAFE <= abs(v) <= MAX_SAFE
                           for point in points for v in point):
        if trace is not None:
            trace["range"] = "exact"
        return exact(points), ("range",)
    left, right = orientation_terms(points)
    orient_det = left-right
    stages = []
    coords = None
    orient_bound = ORIENT_BOUND*(abs(left)+abs(right))
    if trace is not None:
        trace["orientation"] = certificate(orient_det, orient_bound)
    if abs(orient_det) > orient_bound:
        orient = sign(orient_det)
    else:
        stages.append("orientation")
        coords = integers(points)
        p, q = orientation_terms(coords)
        orient = sign(p-q)
    if orient == 0:
        return Decision(0, None), tuple(stages)
    terms = cross_lift_terms(points)
    det = translated_det(terms)
    (a,p,q), (b,r,s), (c,t,u) = terms
    permanent = a*(abs(p)+abs(q)) + b*(abs(r)+abs(s)) + c*(abs(t)+abs(u))
    circle_bound = INCIRCLE_BOUND*permanent
    if trace is not None:
        trace["incircle"] = certificate(det, circle_bound)
    if abs(det) > circle_bound:
        return Decision(orient, sign(det)), tuple(stages)
    stages.append("incircle")
    if coords is None:
        coords = integers(points)
    return Decision(orient, sign(translated_det(cross_lift_terms(coords)))), tuple(stages)


def determinant(rows):
    total = 0
    for order in permutations(range(len(rows))):
        parity = sum(i > j for i,j in combinations(order, 2)) % 2
        term = math.prod(row[j] for row,j in zip(rows, order))
        total += -term if parity else term
    return total


def oracle(points):
    """Independent reference: unshifted homogeneous matrices and Leibniz formula."""
    rows = [(Fraction(x), Fraction(y), 1) for x,y in points]
    orient = sign(determinant(rows[:3]))
    lifted = [(x, y, x*x + y*y, one) for x,y,one in rows]
    return Decision(orient, sign(determinant(lifted)) if orient else None)
