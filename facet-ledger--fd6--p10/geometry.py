"""Convex mesh clipping in a centered coordinate frame of unit blank span."""
from collections import Counter
from math import atan2, sqrt

EPS = 1e-9


class GeometryError(ValueError):
    """The cut cannot be represented at the documented resolution."""


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    r, s, t = b
    return (y*t - z*s, z*r - x*t, x*s - y*r)


def length(a):
    return sqrt(dot(a, a))


def unit(a):
    return tuple(x / length(a) for x in a)


def center(points):
    return tuple(sum(row) / len(points) for row in zip(*points))


def ordered(points, n):
    mid = center(points)
    basis = min([(1, 0, 0), (0, 1, 0), (0, 0, 1)], key=lambda v: abs(dot(v, n)))
    u = unit(cross(basis, n))
    v = cross(n, u)
    return sorted(points, key=lambda p: atan2(dot(sub(p, mid), v), dot(sub(p, mid), u)))


def blank(sizes):
    from itertools import product
    corners = list(product(*[(-size/2, size/2) for size in sizes]))
    faces, planes = {}, {}
    for axis, sym in enumerate("XYZ"):
        for sign, char in ((1, "+"), (-1, "-")):
            n = tuple(sign if j == axis else 0 for j in range(3))
            d = sizes[axis]/2
            tag = "rough" + char + sym
            faces[tag] = ordered([p for p in corners if dot(n, p) == d], n)
            planes[tag] = (n, d)
    return faces, planes


def area(face):
    p = face[0]
    return sum(length(cross(sub(a, p), sub(b, p)))/2 for a, b in zip(face[1:], face[2:]))


def vertices(mesh):
    return sorted({pt for face in mesh.values() for pt in face})


def volume(mesh):
    points = vertices(mesh)
    if not points:
        return 0.
    ref = center(points)
    return sum(dot(sub(face[0], ref), cross(sub(a, ref), sub(b, ref)))/6
               for face in mesh.values() for a, b in zip(face[1:], face[2:]))


def clip(mesh, planes, tag, normal, offset):
    """Shared-edge intersection cache preserves equality of adjacent vertices."""
    if not mesh:
        return {}, "already_empty"
    for label in mesh:
        n, d = planes[label]
        if length(sub(n, normal)) <= EPS and abs(d - offset) <= EPS:
            return mesh, "duplicate"
    delta = {p: dot(p, normal) - offset for p in vertices(mesh)}
    # Classify points in the on-plane band symmetrically before clipping.
    delta = {p: (0 if abs(v) <= EPS else v) for p, v in delta.items()}
    if max(delta.values()) <= 0:
        return mesh, "grazes" if max(delta.values()) == 0 else "misses"
    if min(delta.values()) >= 0:
        return {}, "empties"
    edges, cap, new = {}, set(), {}
    for label, face in mesh.items():
        kept = []
        for a, b in zip(face, face[1:] + face[:1]):
            if delta[a] <= 0:
                kept.append(a)
                if delta[a] == 0:
                    cap.add(a)
            if delta[a] * delta[b] < 0:
                edge = tuple(sorted((a, b)))
                if edge not in edges:
                    lo, hi = edge
                    t = delta[lo] / (delta[lo] - delta[hi])
                    edges[edge] = tuple(x + t*(y-x) for x, y in zip(lo, hi))
                kept.append(edges[edge])
                cap.add(edges[edge])
        if len(kept) >= 3 and area(kept) > EPS**2:
            new[label] = kept
    if len(cap) < 3:
        raise GeometryError("cut cap unresolved at model tolerance")
    new[tag] = ordered(cap, normal)
    return new, "cuts"


def audit(mesh, planes, previous_volume):
    points = vertices(mesh)
    if not points:
        return dict(vertices=0, edges=0, faces=0, euler=None, volume=0., max_violation=0.)
    directed = Counter()
    for label, face in mesh.items():
        n, d = planes[label]
        if len(set(face)) != len(face) or area(face) <= EPS**2:
            raise GeometryError(f"degenerate polygon {label}")
        if max(abs(dot(p, n)-d) for p in face) > 4*EPS:
            raise GeometryError(f"off-plane polygon {label}")
        directed.update(zip(face, face[1:] + face[:1]))
    if any(count != 1 or directed[b, a] != 1 for (a, b), count in directed.items()):
        raise GeometryError("unpaired directed edge at model tolerance")
    edges = len(directed)//2
    euler = len(points)-edges+len(mesh)
    vol = volume(mesh)
    worst = max(0., max(dot(n, p)-d for n, d in planes.values() for p in points))
    if euler != 2 or worst > 4*EPS or vol <= 0 or vol > previous_volume + EPS:
        raise GeometryError("topology, feasibility or decreasing-volume invariant failed")
    return dict(vertices=len(points), edges=edges, faces=len(mesh), euler=euler,
                volume=vol, max_violation=worst)
