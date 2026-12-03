"""Input validation and selection of visible boundaries for nested simple paths."""
from itertools import combinations
from math import isfinite
from geometry import Edge, cross, dot, roots01, row_crossings, winding


def point(a):
    if (not isinstance(a, list) or len(a) != 2 or
            any(type(x) not in (int, float) or not isfinite(x) or abs(x)>1e6 for x in a)):
        raise ValueError("coordinates must be two finite numbers in [-1e6, 1e6]")
    return complex(*a)


def parse_ring(commands):
    if not isinstance(commands, list) or len(commands)<3:
        raise ValueError("a contour needs M, drawing commands, and Z")
    if any(not isinstance(c, list) or not c for c in commands):
        raise ValueError("empty or malformed drawing command")
    if commands[0][0] != 'M' or commands[-1] != ['Z']:
        raise ValueError("each contour must start with M and end with Z")
    p = start = point(commands[0][1:])
    edges = []
    for cmd in commands[1:-1]:
        if cmd[0] == 'L' and len(cmd)==3:
            q = point(cmd[1:])
            edge = Edge.line(p,q)
        elif cmd[0] == 'Q' and len(cmd)==5:
            c, q = point(cmd[1:3]), point(cmd[3:])
            edge = Edge.quad(p,c,q)
            if abs(cross(q-p,c-p)) <= 2e-14*abs(q-p)*abs(c-p):
                if dot(c-p,c-q) > 0:
                    raise ValueError("a collinear retracing quadratic cannot bound a simple contour")
                edge = Edge.line(p,q)
        else:
            raise ValueError("expected L x y or Q cx cy x y")
        if p != q:
            edges.append(edge)
        p = q
    if p != start:
        edges.append(Edge.line(p,start))
    if len(edges)<2:
        raise ValueError("contour has no enclosed area")
    return edges


def intersections(e, f, epsilon):
    """Return intersection locations. Reject shared spans as ambiguous input."""
    if not e.a and f.a:
        return intersections(f,e,epsilon)
    h = f.p-e.p
    if not e.a:
        det = cross(e.b, f.b)
        if abs(det) > 2e-14 * abs(e.b) * abs(f.b):
            t, s = cross(h, f.b)/det, cross(h,e.b)/det
            return [e.at(t)] if -1e-12 <= min(t,s) and max(t,s) <= 1+1e-12 else []
        if abs(cross(h,e.b)) > epsilon*abs(e.b):
            return []
        lo,hi = sorted([dot(h,e.b)/abs(e.b)**2, dot(h+f.b,e.b)/abs(e.b)**2])
        lo,hi = max(0.,lo),min(1.,hi)
        if (hi-lo)*abs(e.b) > epsilon:
            raise ValueError("contours contain coincident spans")
        return [e.at((lo+hi)/2)] if (lo-hi)*abs(e.b) <= epsilon else []

    # In the basis (b,a), a point on e must have coordinates (t,t²).
    det = cross(e.b,e.a)
    u = [cross(v,e.a)/det for v in (h,f.b,f.a)]
    v = [cross(e.b,v)/det for v in (h,f.b,f.a)]
    coeff = [0.]*5
    for i, first in enumerate(u):
        for j, second in enumerate(u):
            coeff[i+j] += first*second
    for i, term in enumerate(v):
        coeff[i] -= term
    if max(map(abs,coeff)) < 5e-13*max(1., max(map(abs,u))**2, max(map(abs,v))):
        bounds = [u[0], sum(u)]
        if u[2] and 0 < (ext := -u[1]/(2*u[2])) < 1:
            bounds.append(u[0]+ext*(u[1]+ext*u[2]))
        lo, hi = max(0., min(bounds)), min(1.,max(bounds))
        if hi-lo > 1e-11:
            raise ValueError("contours contain coincident quadratic spans")
        return [e.at((lo+hi)/2)] if hi >= lo-1e-11 else []
    hits = []
    for s in roots01(coeff):
        t = u[0]+s*(u[1]+s*u[2])
        if -1e-10 <= t <= 1+1e-10 and abs(e.at(t)-f.at(s)) <= 4*epsilon:
            hits.append(f.at(s))
    return hits


def filled(w, rule):
    return w != 0 if rule == 'nonzero' else w%2 != 0


class Shape:
    def __init__(self, doc, rule=None):
        if not isinstance(doc,dict) or not isinstance(doc.get('contours'),list) or not doc['contours']:
            raise ValueError("a nonempty contours array is required")
        self.rule = rule if rule is not None else doc.get('fill','nonzero')
        if self.rule not in ('nonzero','evenodd'):
            raise ValueError("fill must be nonzero or evenodd")
        self.rings = [parse_ring(c) for c in doc['contours']]
        self.edges = [e for ring in self.rings for e in ring]
        pts = []
        for e in self.edges:
            pts.extend([e.p,e.at(1)])
            for a,b in [(e.a.real,e.b.real),(e.a.imag,e.b.imag)]:
                if a and 0 < (t := -b/(2*a)) < 1:
                    pts.append(e.at(t))
        self.bounds = min(p.real for p in pts), min(p.imag for p in pts), max(p.real for p in pts), max(p.imag for p in pts)
        span = max(self.bounds[2]-self.bounds[0], self.bounds[3]-self.bounds[1])
        eps = max(span*1e-9, 1e-12)
        indexed = [(r,i,e) for r,ring in enumerate(self.rings) for i,e in enumerate(ring)]
        for (r,i,e),(s,j,f) in combinations(indexed,2):
            allowed = []
            if r==s and j==i+1:
                allowed.append(f.p)
            if r==s and i==0 and j==len(self.rings[s])-1:
                allowed.append(e.p)
            for z in intersections(e,f,eps):
                if all(abs(z-k)>eps for k in allowed):
                    raise ValueError(f"touching or crossing contours at {z.real:.6g}, {z.imag:.6g}")
        self.boundary = []
        self.active = []
        for n,ring in enumerate(self.rings):
            origin = ring[0].p
            area2 = sum(cross(e.p-origin, e.b+e.a)+cross(e.b,e.a)/3 for e in ring)
            if abs(area2) <= eps**2:
                raise ValueError("zero or numerically unresolved contour area")
            other = [e for j,rr in enumerate(self.rings) if j!=n for e in rr]
            z = ring[0].at(.5)
            outside = winding(row_crossings(other,z.imag),z.real)
            inside = outside+(1 if area2>0 else -1)
            if filled(outside,self.rule) != filled(inside,self.rule):
                self.active.append(n)
                self.boundary.extend(ring)

    def signed(self, z, row=None):
        if row is None:
            row = row_crossings(self.edges,z.imag)
        radius = min(e.distance(z) for e in self.boundary)
        return radius if filled(winding(row,z.real),self.rule) else -radius
