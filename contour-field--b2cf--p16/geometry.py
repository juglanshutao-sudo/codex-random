"""Planar line and quadratic geometry. Coordinates use Cartesian y-up."""
from dataclasses import dataclass
from math import copysign, sqrt
from bisect import bisect_right


def dot(a, b):
    return (a.conjugate() * b).real


def cross(a, b):
    return (a.conjugate() * b).imag


def roots01(coeff):
    """All real root candidates on [0,1], including repeated roots at extrema."""
    scale = max(map(abs, coeff))
    if not scale:
        return []
    c = [x / scale for x in coeff]
    while len(c) > 1 and abs(c[-1]) < 2e-15:
        c.pop()
    if len(c) == 1:
        return []
    if len(c) == 2:
        t = -c[0] / c[1]
        return [min(1., max(0., t))] if -2e-14 <= t <= 1+2e-14 else []
    if len(c) == 3:
        a, b, d = c[2], c[1], c[0]
        disc = b*b - 4*a*d
        if disc < -8e-15 * (b*b+abs(4*a*d)):
            return []
        u = -.5*(b + copysign(sqrt(max(0., disc)), b))
        candidates = [u/a, d/u] if u else [-b/(2*a)]
        return sorted(set(min(1., max(0., t)) for t in candidates if -2e-14 <= t <= 1+2e-14))

    def val(t):
        result = c[-1]
        for k in reversed(c[:-1]):
            result = result*t+k
        return result

    cuts = [0., *roots01([k*c[k] for k in range(1, len(c))]), 1.]
    result = [t for t in cuts if abs(val(t)) <= 1e-14]
    for l, r in zip(cuts, cuts[1:]):
        a, b = val(l), val(r)
        if a*b >= 0:
            continue
        for _ in range(47):
            m = (l+r)/2
            v = val(m)
            if v == 0:
                l = r = m
                break
            if (v < 0) == (a < 0):
                l = m
            else:
                r = m
        result.append((l+r)/2)
    return sorted(set(result))


@dataclass(frozen=True)
class Edge:
    p: complex
    b: complex
    a: complex

    @classmethod
    def line(cls, p, q):
        return cls(p, q-p, 0j)

    @classmethod
    def quad(cls, p, c, q):
        return cls(p, 2*(c-p), (q-c)-(c-p))

    def at(self, t):
        return self.p + t*(self.b + t*self.a)

    def distance(self, z):
        c = self.p-z
        if self.a == 0:
            bb = dot(self.b, self.b)
            t = min(1., max(0., -dot(c, self.b)/bb)) if bb else 0.
            return abs(c+t*self.b)
        coeff = [dot(c,self.b), dot(self.b,self.b)+2*dot(c,self.a),
                 3*dot(self.a,self.b), 2*dot(self.a,self.a)]
        candidates = [0., 1., *roots01(coeff)]
        return min(abs(c+t*(self.b+t*self.a)) for t in candidates)

    def crossings(self, y):
        # Split at the horizontal tangent. Lower endpoints count, upper do not.
        ay, by = self.a.imag, self.b.imag
        turn = -by/(2*ay) if ay else -1
        cuts = [0., turn, 1.] if 0 < turn < 1 else [0., 1.]
        hits = []
        for l, r in zip(cuts, cuts[1:]):
            yl, yr = self.at(l).imag, self.at(r).imag
            if min(yl,yr) <= y < max(yl,yr):
                if y == yl:
                    t = l
                elif y == yr:
                    t = r
                else:
                    # Solve within a monotone piece, with stable local endpoints.
                    lo, hi = l, r
                    for _ in range(49):
                        m = (lo+hi)*.5
                        if (self.at(m).imag < y) == (yl < yr):
                            lo = m
                        else:
                            hi = m
                    t = (lo+hi)*.5
                hits.append((self.at(t).real, 1 if yr > yl else -1))
        return hits


def row_crossings(edges, y):
    hits = sorted(hit for edge in edges for hit in edge.crossings(y))
    xs, sums = [], [0]
    for x, sign in hits:
        xs.append(x)
        sums.append(sums[-1] + sign)
    return xs, sums


def winding(row, x):
    xs, sums = row
    return sums[-1] - sums[bisect_right(xs, x)]
