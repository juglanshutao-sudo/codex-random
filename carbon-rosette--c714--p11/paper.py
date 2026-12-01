"""Convex clipping kernel for ideal flat paper with finite punch footprints."""
from dataclasses import dataclass
from math import cos, hypot, pi, radians, sin

EPS = 1e-9
SQUARE = ((-100, -100), (100, -100), (100, 100), (-100, 100))


def signed_area(poly):
    return sum(a[0]*b[1] - a[1]*b[0] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def clip(poly, normal, offset):
    """Keep n·p <= offset. Edge crossings interpolate actual signed distances."""
    if not poly:
        return ()
    result = []
    a = poly[-1]
    ax, ay = normal
    da = ax*a[0] + ay*a[1] - offset
    for b in poly:
        db = ax*b[0] + ay*b[1] - offset
        if (da < -EPS and db > EPS) or (da > EPS and db < -EPS):
            t = da / (da-db)
            result.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
        if db <= EPS:
            result.append(b)
        a, da = b, db
    return tuple(result) if abs(signed_area(result)) > EPS else ()


def overlap(subject, boundary):
    if signed_area(boundary) < 0:
        boundary = boundary[::-1]
    for a, b in zip(boundary, boundary[1:] + boundary[:1]):
        normal = b[1]-a[1], a[0]-b[0]
        subject = clip(subject, normal, normal[0]*a[0] + normal[1]*a[1])
        if not subject:
            break
    return subject


@dataclass(frozen=True)
class Crease:
    nx: float
    ny: float
    d: float

    @classmethod
    def from_score(cls, angle, offset):
        theta = radians(angle)
        return cls(cos(theta), sin(theta), offset)

    def reflect(self, p):
        amount = 2*(p[0]*self.nx + p[1]*self.ny - self.d)
        return p[0]-amount*self.nx, p[1]-amount*self.ny


@dataclass(frozen=True)
class Face:
    poly: tuple
    history: str
    reflections: tuple

    def source(self, poly):
        for crease in reversed(self.reflections):
            poly = tuple(crease.reflect(p) for p in poly)
        return poly


def fold(faces, crease):
    # Moving packet flips on top. The global word encodes branch history.
    fixed, moved = [], []
    for face in faces:
        for moving in (False, True):
            sign = -1 if moving else 1
            piece = clip(face.poly, (sign*crease.nx, sign*crease.ny), sign*crease.d)
            if not piece:
                continue
            reflections = face.reflections
            if moving:
                piece = tuple(crease.reflect(p) for p in piece)
                reflections += (crease,)
            (moved if moving else fixed).append(
                Face(piece, face.history+str(int(moving)), reflections))
    return fixed + moved[::-1]


def die(kind, x, y, length, width, angle):
    if kind == 'diamond':
        shape = ((1,0),(0,1),(-1,0),(0,-1))
    elif kind == 'oval':
        shape = tuple((cos(i*pi/24), sin(i*pi/24)) for i in range(48))
    else:  # convex pointed lens, with differently bowed sides for a nib
        xs = [i/12-1 for i in range(25)]
        lower = .35 if kind == 'nib' else 1
        shape = [(t, 1-t*t) for t in xs]+[(t, -lower*(1-t*t)) for t in xs[-2:0:-1]]
    c, s = cos(radians(angle)), sin(radians(angle))
    return tuple((x+.5*(u*length*c-v*width*s), y+.5*(u*length*s+v*width*c))
                 for u, v in shape)


def unfold(score):
    faces = [Face(SQUARE, '', ())]
    stages = [faces]
    for angle, offset in score['folds']:
        faces = fold(faces, Crease.from_score(angle, offset))
        stages.append(faces)
    pieces = []
    for index, punch in enumerate(score['punches'], 1):
        footprint = die(*punch)
        area = abs(signed_area(footprint))
        for face in faces:
            cut = overlap(footprint, face.poly)
            if cut:
                pieces.append({'punch': index, 'layer': face.history or '-',
                               'fraction': min(1.0, abs(signed_area(cut))/area),
                               'folded': cut, 'source': face.source(cut)})
    return stages, pieces
